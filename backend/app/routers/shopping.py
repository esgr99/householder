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
    return db.scalars(select(ShoppingItem).order_by(ShoppingItem.id)).all()


@router.post("", response_model=ShoppingItemRead, status_code=status.HTTP_201_CREATED)
def create_item(payload: ShoppingItemCreate, db: DbSession):
    item = ShoppingItem(name=payload.name.strip(), quantity=payload.quantity.strip())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/{item_id}", response_model=ShoppingItemRead)
def update_item(item_id: int, payload: ShoppingItemUpdate, db: DbSession):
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
    db.delete(_get_item(db, item_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def clear_list(db: DbSession):
    """Remove every item, checked or not ("Alle löschen")."""
    db.execute(delete(ShoppingItem))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
