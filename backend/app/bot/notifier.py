import logging
from collections.abc import Awaitable, Callable
from typing import Any

from telegram import Bot
from telegram.error import TelegramError

from app.core.config import get_settings
from app.models.observacion import Observacion
from app.models.usuario import Usuario

logger = logging.getLogger(__name__)
SignedUrlFactory = Callable[..., Awaitable[str]]


async def _with_bot(send: Callable[[Bot], Awaitable[Any]]) -> str:
    token = get_settings().telegram_bot_token
    if token is None:
        logger.warning("Telegram no está configurado; no se envió notificación")
        return "no_configurado"
    bot = Bot(token.get_secret_value())
    initialized = False
    try:
        await bot.initialize()
        initialized = True
        await send(bot)
    except TelegramError:
        logger.exception("Telegram rechazó o no pudo entregar una notificación")
        return "error"
    finally:
        if initialized:
            await bot.shutdown()
    return "enviada"


async def notify_assignment(
    responsible: Usuario,
    observation: Observacion,
    *,
    signed_url_factory: SignedUrlFactory,
) -> str:
    if not responsible.telegram_chat_id:
        logger.warning("Responsable sin telegram_chat_id; notificación pendiente")
        return "destinatario_sin_chat_id"

    text = (
        f"Nueva observación asignada · {observation.recinto.nombre}\n"
        f"{observation.categoria or 'Observación'}: {observation.descripcion or ''}\n"
        f"Vencimiento: {observation.plazo_limite.isoformat() if observation.plazo_limite else 'por definir'}\n"
        "Envía /evidencia <id> y luego la foto de corrección."
    )

    async def send(bot: Bot) -> None:
        if observation.foto_antes_path:
            photo_url = await signed_url_factory(path=observation.foto_antes_path)
            await bot.send_photo(
                chat_id=responsible.telegram_chat_id,
                photo=photo_url,
                caption=text[:1024],
            )
        else:
            await bot.send_message(chat_id=responsible.telegram_chat_id, text=text)

    return await _with_bot(send)


async def notify_contractor(responsible: Usuario, text: str) -> str:
    if not responsible.telegram_chat_id:
        logger.warning("Responsable sin telegram_chat_id; notificación pendiente")
        return "destinatario_sin_chat_id"
    return await _with_bot(
        lambda bot: bot.send_message(chat_id=responsible.telegram_chat_id, text=text[:4000])
    )


async def notify_postventa(
    recipients: list[Usuario],
    observation: Observacion,
) -> list[str]:
    message = (
        f"Observación escalada · {observation.recinto.nombre} · "
        f"{observation.categoria or 'Observación'} · "
        f"departamento {observation.recinto.departamento.nombre} · "
        f"ID {observation.id}"
    )
    results = []
    for recipient in recipients:
        if recipient.telegram_chat_id:
            results.append(await notify_contractor(recipient, message))
    if not results:
        logger.warning("No hay usuarios de postventa con chat de Telegram configurado")
    return results
