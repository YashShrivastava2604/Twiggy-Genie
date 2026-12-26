export const cities = [
    "Bengaluru",
    "Mumbai",
    "Delhi",
    "Hyderabad",
    "Chennai",
    "Pune",
  ],
  diets = ["veg", "jain", "eggetarian", "nonveg"],
  allergens = [
    "dairy",
    "gluten",
    "soy",
    "peanut",
    "tree_nut",
    "egg",
    "shellfish",
  ];
export const centers = {
  Bengaluru: [12.9716, 77.5946],
  Mumbai: [19.076, 72.8777],
  Delhi: [28.6139, 77.209],
  Hyderabad: [17.385, 78.4867],
  Chennai: [13.0827, 80.2707],
  Pune: [18.5204, 73.8567],
};
export const initial = {
  diet: "veg",
  allergens: [],
  city: "Bengaluru",
  budget: 500,
};
export const prompts = [
  "Order something spicy under ₹300 within 30 minutes",
  "Find a light vegetarian lunch",
  "Suggest a dinner without dairy",
  "Show me something delicious under ₹200",
];
export const steps = [
  "PLACED",
  "ACCEPTED",
  "PREPARING",
  "OUT_FOR_DELIVERY",
  "DELIVERED",
];
