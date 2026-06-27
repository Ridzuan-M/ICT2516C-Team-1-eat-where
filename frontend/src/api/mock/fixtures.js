// Fake data for local development (no backend yet). Shapes mirror the agreed
// API contract so swapping to the real API later needs no component changes.

export const users = [
  {
    user_id: 1,
    name: "Reviewer Rachel",
    email: "rachel@example.com",
    role: "reviewer",
    bio: "I eat out far too often.",
    status: "active",
  },
  {
    user_id: 2,
    name: "Admin Aisha",
    email: "aisha@example.com",
    role: "administrator",
    bio: "",
    status: "active",
  },
];

export const restaurants = [
  {
    restaurant_id: 1,
    restaurant_name: "Tampines Tom Yum",
    cuisine_type: "Thai",
    location: "Tampines",
    description: "Spicy and cheap.",
    rating: 4.8,
    lat: 1.3536,
    lng: 103.945,
  },
  {
    restaurant_id: 2,
    restaurant_name: "Clementi Chicken Rice",
    cuisine_type: "Singaporean",
    location: "Clementi",
    description: "Hawker classic.",
    rating: 4.2,
    lat: 1.3151,
    lng: 103.7649,
  },
];

export const reviews = [
  {
    review_id: 1,
    restaurant_id: 1,
    user_id: 1,
    rating: 5,
    review_text: "Best tom yum on the east side.",
    status: "published",
  },
  {
    review_id: 2,
    restaurant_id: 2,
    user_id: 1,
    rating: 4,
    review_text: "Solid and reliable.",
    status: "published",
  },
];
