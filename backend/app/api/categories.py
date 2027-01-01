from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import require_admin
from app.models import Category
from app.schemas.product import CategoryResponse

router = APIRouter(prefix="/categories", tags=["Categories"],
                   dependencies=[Depends(require_admin)])


@router.get("", response_model=list[CategoryResponse])
def get_categories(db: Session = Depends(get_db)):
    return db.scalars(select(Category).order_by(Category.name)).all()
