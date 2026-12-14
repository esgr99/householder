"""Endpoints for the shared shopping list (Einkaufsliste)."""

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import DbSession
from app.models import ShoppingItem
from app.schemas import ShoppingItemCreate, ShoppingItemRead, ShoppingItemUpdate

router = APIRouter(prefix="/shopping-items", tags=["Einkaufsliste"])


def _get_item(db: Session, item_id: int) -> ShoppingItem:
    item = db.get(ShoppingItem, item_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Artikel nicht gefunden")
    return item


@router.get("", response_model=list[ShoppingItemRead])
def list_items(db: DbSession):
    """List all items on the shopping list.

    Args:
        db: Database session.

    Returns:
        All items, checked or not, in the order they were added.
    """
    return db.scalars(select(ShoppingItem).order_by(ShoppingItem.id)).all()


@router.post("", response_model=ShoppingItemRead, status_code=status.HTTP_201_CREATED)
def create_item(payload: ShoppingItemCreate, db: DbSession):
    """Add an item to the shopping list.

    Spaces at the start and end of name and quantity are removed.

    Args:
        payload: Name and quantity of the new item.
        db: Database session.

    Returns:
        The new item.
    """
    item = ShoppingItem(name=payload.name.strip(), quantity=payload.quantity.strip())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/{item_id}", response_model=ShoppingItemRead)
def update_item(item_id: int, payload: ShoppingItemUpdate, db: DbSession):
    """Change an item: rename it, change the quantity, or check / uncheck it.

    Only the fields you send are changed.

    Args:
        item_id: Id of the item.
        payload: The fields to change.
        db: Database session.

    Returns:
        The updated item.

    Raises:
        HTTPException: 404 if the item does not exist.
    """
    item = _get_item(db, item_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        if value is None:
            continue
        setattr(item, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int, db: DbSession):
    """Delete one item from the shopping list.

    Args:
        item_id: Id of the item.
        db: Database session.

    Returns:
        An empty response with status 204.

    Raises:
        HTTPException: 404 if the item does not exist.
    """
    db.delete(_get_item(db, item_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def clear_list(db: DbSession):
    """Delete every item on the list, checked or not ("Alle löschen").

    The app asks the user to confirm before it calls this.

    Args:
        db: Database session.

    Returns:
        An empty response with status 204.
    """
    db.execute(delete(ShoppingItem))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
