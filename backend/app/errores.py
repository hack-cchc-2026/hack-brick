"""Errores de negocio que la API traduce a respuestas HTTP."""


class ErrorNegocio(Exception):
    codigo = 422


class NoExiste(ErrorNegocio):
    codigo = 404


class EstadoInvalido(ErrorNegocio):
    codigo = 409


class ServicioCaido(ErrorNegocio):
    codigo = 502
