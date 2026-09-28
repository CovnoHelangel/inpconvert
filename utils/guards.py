from typing import TypeGuard


__all__ = ["istruthy"]


def istruthy[TruthyType, FalsyType](
        object_: TruthyType | FalsyType | None,
        /
) -> TypeGuard[TruthyType]:
    """
    A type guard function for determining whether an object evaluates to truthy

    Parameters
    ----------
    object_ : TruthyType | FalsyType | None
        The object to be evaluated for truthiness.

    Returns
    -------
    TypeGuard[TruthyType]
        Returns ``True`` if the object is truthy, ``False`` if it is falsy or ``None``.
    """
    return bool(object_)
