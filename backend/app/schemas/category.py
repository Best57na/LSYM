from typing import Literal, get_args

from pydantic import BaseModel

type CategoryId = Literal[
    "food",
    "transport",
    "shopping",
    "bills",
    "health",
    "entertainment",
    "education",
    "transfer",
    "other",
]

CATEGORY_IDS: tuple[str, ...] = get_args(CategoryId.__value__)


class Category(BaseModel):
    id: CategoryId
    label: str
    label_th: str
    # Short hint for the AI: what belongs in this category.
    description: str


CATEGORIES: list[Category] = [
    Category(
        id="food",
        label="Food & Drink",
        label_th="อาหารและเครื่องดื่ม",
        description=(
            "restaurants, cafes, street food, groceries, food delivery (GrabFood, LINE MAN)"
        ),
    ),
    Category(
        id="transport",
        label="Transport",
        label_th="การเดินทาง",
        description="BTS, MRT, taxi, Grab/Bolt rides, fuel, tolls, parking, flights",
    ),
    Category(
        id="shopping",
        label="Shopping",
        label_th="ช้อปปิ้ง",
        description="clothes, electronics, Shopee, Lazada, department stores, convenience stores",
    ),
    Category(
        id="bills",
        label="Bills & Utilities",
        label_th="บิลและค่าสาธารณูปโภค",
        description="electricity, water, internet, phone, rent, insurance, subscriptions",
    ),
    Category(
        id="health",
        label="Health",
        label_th="สุขภาพ",
        description="hospital, clinic, pharmacy, dental, gym, sports",
    ),
    Category(
        id="entertainment",
        label="Entertainment",
        label_th="ความบันเทิง",
        description="movies, concerts, games, streaming, travel and hotels",
    ),
    Category(
        id="education",
        label="Education",
        label_th="การศึกษา",
        description="tuition, courses, books, school fees",
    ),
    Category(
        id="transfer",
        label="Transfer",
        label_th="โอนเงิน",
        description="money sent to a person (friends, family) with no clear purchase",
    ),
    Category(
        id="other",
        label="Other",
        label_th="อื่น ๆ",
        description="anything that fits no other category",
    ),
]
