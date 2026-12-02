// These mirror the Pydantic models in the backend (app/kpis.py, app/late_orders.py).

export interface DailyKpi {
  city: string;
  day: string;
  orders: number;
  avg_delivery_minutes: number;
  late_rate: number;
  second_courier_rate: number;
}

export type BucketBy = "hour" | "weight" | "couriers";

export interface Bucket {
  bucket: string;
  orders: number;
  late_orders: number;
  late_rate: number;
  lift: number;
  share_of_late: number;
  avg_minutes_late: number;
}

export interface LateOrdersReport {
  city: string;
  start: string;
  end: string;
  by: BucketBy;
  orders: number;
  late_orders: number;
  late_rate: number;
  buckets: Bucket[];
}

export interface AskResponse {
  question: string;
  answer: string;
  key_numbers: { label: string; value: string }[];
  tool_calls: { name: string; input: Record<string, unknown> }[];
  sources: string[]; // playbook sections, e.g. "dinner-peak > Actions"
}

export interface HeatCell {
  weekday: number; // 0 = Monday ... 6 = Sunday
  hour: number;
  orders: number;
  late_rate: number;
}
