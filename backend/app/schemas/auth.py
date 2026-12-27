from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
City = Literal["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"]
Allergen = Literal["dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"]


class Preferences(BaseModel):
    diet: Diet = "nonveg"
    allergens: list[Allergen] = Field(default_factory=list, max_length=7)
    city: City
    budget: int = Field(default=500, gt=0, le=1000000)

    @field_validator("allergens")
    @classmethod
    def unique_allergens(cls, value):
        return sorted(set(value))


class Signup(Preferences):
    email: EmailStr
    name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AddressInput(BaseModel):
    label: str = Field(min_length=1, max_length=80)
    address: str = Field(min_length=5, max_length=1000)
    city: City
    lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    lng: float = Field(ge=-180, le=180, allow_inf_nan=False)
    is_default: bool = True
