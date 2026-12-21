export type Role = "user" | "admin";

export type User = {
  id: string;
  email: string;
  full_name: string;
  phone: string | null;
  role: Role;
  created_at: string;
};

export type AdminUser = User & {
  is_active: boolean;
  updated_at: string;
};
