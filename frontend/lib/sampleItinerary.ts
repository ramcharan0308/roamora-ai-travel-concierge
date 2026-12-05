export interface PreviewStop {
  time: string;
  title: string;
  category: "Stay" | "Activity" | "Dining" | "Transport";
  costInr: number;
}

export interface PreviewDay {
  day: number;
  location: string;
  summary: string;
  stops: PreviewStop[];
}

export const SAMPLE_KERALA_PREVIEW = {
  title: "5 Days in Kerala",
  subtitle: "Family of 4 · Kochi, Munnar & Alleppey",
  maxBudgetInr: 50000,
  totalEstimatedInr: 46805,
  remainingBudgetInr: 3195,
  categories: [
    { label: "Stays", amountInr: 17200, color: "#122F29", pct: 37 },
    { label: "Transport", amountInr: 10800, color: "#C97652", pct: 23 },
    { label: "Activities", amountInr: 7950, color: "#164E43", pct: 17 },
    { label: "Meals", amountInr: 7600, color: "#8BA88E", pct: 16 },
    { label: "Contingency", amountInr: 3255, color: "#D8CFC0", pct: 7 },
  ],
  days: [
    {
      day: 1,
      location: "Kochi",
      summary: "Heritage waterfront arrival & spice-quarter walk",
      stops: [
        { time: "09:30", title: "Private AC Cab · Airport to Fort Kochi", category: "Transport", costInr: 1600 },
        { time: "11:30", title: "Chinese Fishing Nets & Coastal Walk", category: "Activity", costInr: 0 },
        { time: "13:15", title: "Malabar Family Lunch · Fort Kochi", category: "Dining", costInr: 1400 },
        { time: "16:00", title: "Mattancherry Palace & Spice Market", category: "Activity", costInr: 450 },
        { time: "19:30", title: "Heritage Courtyard Homestay (2 Rooms)", category: "Stay", costInr: 4200 },
      ],
    },
    {
      day: 2,
      location: "Munnar",
      summary: "Scenic hill ascent & tea estate trails",
      stops: [
        { time: "08:30", title: "Kochi to Munnar Scenic Cab Transfer", category: "Transport", costInr: 3200 },
        { time: "13:00", title: "Hillside Spice Garden Lunch", category: "Dining", costInr: 1500 },
        { time: "15:00", title: "Tata Tea Museum & Tasting", category: "Activity", costInr: 800 },
        { time: "19:00", title: "Munnar Valley Eco-Lodge (2 Rooms)", category: "Stay", costInr: 4400 },
      ],
    },
    {
      day: 3,
      location: "Munnar",
      summary: "Eravikulam ridge views & serene dam reservoir",
      stops: [
        { time: "08:30", title: "Eravikulam National Park", category: "Activity", costInr: 1800 },
        { time: "13:00", title: "Munnar Town Traditional Sadhya", category: "Dining", costInr: 1400 },
        { time: "15:30", title: "Mattupetty Dam & Echo Point", category: "Activity", costInr: 900 },
        { time: "19:30", title: "Munnar Valley Eco-Lodge (2 Rooms)", category: "Stay", costInr: 4400 },
      ],
    },
    {
      day: 4,
      location: "Alleppey",
      summary: "Backwater canals & sunset shikara glide",
      stops: [
        { time: "08:30", title: "Munnar to Alleppey Valley Transfer", category: "Transport", costInr: 3600 },
        { time: "13:30", title: "Backwater Kitchen Fish & Veg Thali", category: "Dining", costInr: 1700 },
        { time: "16:00", title: "Private Family Shikara Canal Cruise", category: "Activity", costInr: 2800 },
        { time: "19:30", title: "Lagoon-View Resort Stay (2 Rooms)", category: "Stay", costInr: 4200 },
      ],
    },
    {
      day: 5,
      location: "Kochi",
      summary: "Morning lagoon walk & relaxed departure",
      stops: [
        { time: "08:30", title: "Alleppey Beach Morning Stroll", category: "Activity", costInr: 0 },
        { time: "11:00", title: "Alleppey to Kochi Return Transfer", category: "Transport", costInr: 2400 },
        { time: "13:30", title: "Farewell Kerala Cafe Lunch", category: "Dining", costInr: 1600 },
        { time: "16:00", title: "Jew Town Art Galleries & Departure", category: "Activity", costInr: 1200 },
      ],
    },
  ] satisfies PreviewDay[],
};
