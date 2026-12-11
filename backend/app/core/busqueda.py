"""Utilidades de busqueda de texto para PostgreSQL.

``LIKE``/``ILIKE`` distinguen acentos, por lo que escribir "alejandra rios"
no encuentra a "Alejandra Ríos". Estas funciones normalizan el termino y la
columna con la misma tabla de equivalencias para que la busqueda sea
insensible a mayusculas y acentos.
"""

from sqlalchemy import func

# Equivalencias usadas tanto en Python como en la funcion SQL ``translate``.
_TABLA_ACENTOS = str.maketrans(
    "áéíóúüñÁÉÍÓÚÜÑ", "aeiouunAEIOUUN"
)


def sin_acentos(valor: str) -> str:
    """Normaliza un termino de busqueda: minusculas y sin acentos."""
    return valor.translate(_TABLA_ACENTOS).lower()


def columna_sin_acentos(columna):
    """Expresion SQL que compara el texto sin acentos y en minusculas."""
    return func.lower(
        func.translate(columna, "áéíóúüñÁÉÍÓÚÜÑ", "aeiouunAEIOUUN")
    )
