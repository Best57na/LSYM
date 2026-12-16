import {
  BookOpen,
  Car,
  Clapperboard,
  HeartPulse,
  Receipt,
  Send,
  ShoppingBag,
  Tag,
  UtensilsCrossed,
  type LucideIcon,
} from "lucide-react";

import type { CategoryId } from "@/types/api";

// Same ids and order as backend/app/schemas/category.py.
export const CATEGORIES: { id: CategoryId; label: string; labelTh: string; icon: LucideIcon }[] = [
  { id: "food", label: "Food & Drink", labelTh: "อาหาร", icon: UtensilsCrossed },
  { id: "transport", label: "Transport", labelTh: "เดินทาง", icon: Car },
  { id: "shopping", label: "Shopping", labelTh: "ช้อปปิ้ง", icon: ShoppingBag },
  { id: "bills", label: "Bills & Utilities", labelTh: "บิล", icon: Receipt },
  { id: "health", label: "Health", labelTh: "สุขภาพ", icon: HeartPulse },
  { id: "entertainment", label: "Entertainment", labelTh: "บันเทิง", icon: Clapperboard },
  { id: "education", label: "Education", labelTh: "การศึกษา", icon: BookOpen },
  { id: "transfer", label: "Transfer", labelTh: "โอนเงิน", icon: Send },
  { id: "other", label: "Other", labelTh: "อื่น ๆ", icon: Tag },
];

const byId = new Map(CATEGORIES.map((c) => [c.id, c]));

export function getCategory(id: CategoryId) {
  return byId.get(id) ?? CATEGORIES[CATEGORIES.length - 1];
}
