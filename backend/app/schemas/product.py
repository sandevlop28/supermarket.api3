from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


# Category Response
class CategoryResponse(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


# Product Creation
class ProductCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    category_id: int = Field(gt=0, le=2**63 - 1, strict=True)

    name: str = Field(
        min_length=1,
        max_length=150
    )

    barcode: str = Field(
        min_length=1,
        max_length=50
    )

    price: Decimal = Field(
        gt=0,
        max_digits=14,
        decimal_places=2
    )

    min_stock: int = Field(
        default=5,
        ge=0, le=2_147_483_647,
        strict=True
    )


# Product Update
class ProductUpdate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    category_id: int | None = Field(
        default=None,
        gt=0, le=2**63 - 1, strict=True)

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=150
    )

    barcode: str | None = Field(
        default=None,
        min_length=1,
        max_length=50
    )

    price: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=14,
        decimal_places=2
    )

    min_stock: int | None = Field(
        default=None,
        ge=0, le=2_147_483_647,
        strict=True
    )

    active: bool | None = Field(
        default=None,
        strict=True
    )

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field")

        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")

        return self


# Product Response
class ProductResponse(BaseModel):

    id: int
    category_id: int
    name: str
    barcode: str
    price: Decimal
    stock: int
    min_stock: int
    active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StockAddition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quantity: int = Field(gt=0, le=2_147_483_647, strict=True)
