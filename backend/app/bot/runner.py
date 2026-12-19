import logging
from datetime import datetime, timezone
from uuid import UUID

from telegram import Update
from telegram.ext import Application, ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters

from app.core.config import get_settings
from app.db.session import AsyncSessionFactory
from app.db.storage import StorageService
from app.models.observacion import Observacion
from app.models.recinto import Recinto
from app.models.usuario import Usuario
from app.services.audit import registrar_acceso
from app.services.ia_pipeline import compare_evidence
from app.services.state_machine import transition_observation
from app.services.telegram_linking import hash_linking_code, is_linking_code_valid
from sqlalchemy import select
from sqlalchemy.orm import selectinload

logger = logging.getLogger(__name__)


async def _start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text(
            "BrickIA Postventa: usa /evidencia ID_OBSERVACION y envía la foto de corrección."
        )


async def _set_evidence_target(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None:
        return
    if not context.args:
        await update.message.reply_text("Uso: /evidencia ID_OBSERVACION")
        return
    try:
        observation_id = UUID(context.args[0])
    except ValueError:
        await update.message.reply_text("El ID de observación no es válido.")
        return
    context.user_data["evidence_observation_id"] = str(observation_id)
    await update.message.reply_text("Envía ahora la foto de corrección.")


async def _receive_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None or update.effective_chat is None:
        return
    raw_observation_id = context.user_data.get("evidence_observation_id")
    if not raw_observation_id:
        await update.message.reply_text("Primero indica la observación: /evidencia ID_OBSERVACION")
        return

    async with AsyncSessionFactory() as session:
        contractor = await session.scalar(
            select(Usuario).where(
                Usuario.telegram_chat_id == str(update.effective_chat.id),
                Usuario.rol == "subcontratista",
                Usuario.activo.is_(True),
            )
        )
        observation = await session.scalar(
            select(Observacion)
            .where(Observacion.id == UUID(raw_observation_id))
            .options(
                selectinload(Observacion.recinto).selectinload(Recinto.departamento),
                selectinload(Observacion.historial),
            )
        )
        if contractor is None:
            await update.message.reply_text("Este chat no está vinculado a un responsable activo.")
            return
        if (
            observation is None
            or observation.responsable_id != contractor.id
            or observation.estado not in {"asignada", "rechazada", "escalada"}
        ):
            await update.message.reply_text("No tienes una observación activa asignada con ese ID.")
            return

        photo = update.message.photo[-1]
        telegram_file = await photo.get_file()
        image_bytes = bytes(await telegram_file.download_as_bytearray())
        path = f"observaciones/{observation.id}/telegram-{photo.file_unique_id}.jpg"
        await StorageService().upload_bytes(
            path=path,
            content=image_bytes,
            content_type="image/jpeg",
        )
        comparison = compare_evidence(
            has_before=bool(observation.foto_antes_path),
            has_after=True,
        ).model_dump()
        transition_observation(
            observation,
            "pendiente_verificacion",
            user_id=contractor.id,
            action="evidencia_despues_recibida_telegram",
            detail={"comparacion_ia": comparison},
        )
        observation.foto_despues_path = path
        observation.comparacion_ia = comparison
        await session.commit()

    context.user_data.pop("evidence_observation_id", None)
    await update.message.reply_text(
        "Evidencia recibida. La observación quedó pendiente de verificación del inspector."
    )


async def _link_account(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None or update.effective_chat is None:
        return
    if update.effective_chat.type != "private":
        await update.message.reply_text("Vincula tu cuenta escribiendo al bot en un chat privado.")
        return
    if not context.args:
        await update.message.reply_text("Uso: /vincular CODIGO")
        return

    secret = get_settings().jwt_secret_key.get_secret_value()
    digest = hash_linking_code(context.args[0], secret=secret)
    chat_id = str(update.effective_chat.id)
    now = datetime.now(timezone.utc)
    async with AsyncSessionFactory() as session:
        usuario = await session.scalar(
            select(Usuario).where(Usuario.codigo_vinculacion_hash == digest)
        )
        if (
            usuario is None
            or not usuario.activo
            or usuario.rol != "subcontratista"
            or not is_linking_code_valid(usuario.codigo_vinculacion_expira_at, now)
        ):
            # Mensaje genérico: no revela si el código existió, venció o no corresponde.
            await update.message.reply_text("El código no es válido o venció. Pide uno nuevo a tu administrador.")
            return
        chat_en_uso = await session.scalar(
            select(Usuario.id).where(Usuario.telegram_chat_id == chat_id, Usuario.id != usuario.id)
        )
        if chat_en_uso is not None:
            await update.message.reply_text("Este chat ya está vinculado a otra cuenta.")
            return

        usuario.telegram_chat_id = chat_id
        usuario.codigo_vinculacion_hash = None
        usuario.codigo_vinculacion_expira_at = None
        registrar_acceso(
            session,
            evento="telegram_vinculado",
            usuario_id=usuario.id,
            ip=None,
            user_agent=None,
        )
        await session.commit()
    await update.message.reply_text("Chat vinculado. Aquí recibirás las observaciones que te asignen.")


async def start_bot() -> Application | None:
    settings = get_settings()
    if settings.telegram_bot_token is None:
        logger.info("Bot de Telegram desactivado: TELEGRAM_BOT_TOKEN no está configurado")
        return None

    application = ApplicationBuilder().token(
        settings.telegram_bot_token.get_secret_value()
    ).build()
    application.add_handler(CommandHandler("start", _start))
    application.add_handler(CommandHandler("evidencia", _set_evidence_target))
    application.add_handler(CommandHandler("vincular", _link_account))
    application.add_handler(MessageHandler(filters.PHOTO, _receive_photo))
    initialized = False
    started = False
    try:
        await application.initialize()
        initialized = True
        await application.start()
        started = True
        if application.updater is None:
            raise RuntimeError("La aplicación de Telegram no tiene updater de Long Polling")
        await application.updater.start_polling(allowed_updates=Update.ALL_TYPES)
    except Exception:
        if application.updater is not None and application.updater.running:
            await application.updater.stop()
        if started and application.running:
            await application.stop()
        if initialized:
            await application.shutdown()
        raise
    logger.info("Bot de BrickIA iniciado con Long Polling")
    return application


async def stop_bot(application: Application | None) -> None:
    if application is None:
        return
    try:
        if application.updater is not None and application.updater.running:
            await application.updater.stop()
    finally:
        try:
            if application.running:
                await application.stop()
        finally:
            await application.shutdown()
    logger.info("Bot de BrickIA detenido")
