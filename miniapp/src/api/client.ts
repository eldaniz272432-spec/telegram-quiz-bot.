const API_BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api/v1";

export type UserRole = "parent" | "child";
export type AgeGroup = "6-8" | "9-11" | "12-14";
export type DefaultEnv = "home" | "yard" | "park" | "gym";

export interface ChildOnboardingInput {
  nickname: string;
  age_group: AgeGroup;
  default_env: DefaultEnv;
}

export interface OnboardingRequest {
  telegram_id: number;
  role: UserRole;
  timezone: string;
  child: ChildOnboardingInput;
}

export interface UserResponse {
  id: string;
  telegram_id: number;
  role: UserRole;
  timezone: string;
  created_at: string;
}

export interface ChildProfileResponse {
  id: string;
  parent_id: string;
  child_user_id: string | null;
  nickname: string;
  age_group: AgeGroup;
  default_env: DefaultEnv;
  invite_code: string;
}

export interface OnboardingResponse {
  onboarding_completed: boolean;
  user: UserResponse;
  child_profile: ChildProfileResponse;
}

export interface InviteAcceptRequest {
  invite_code: string;
  telegram_id: number;
  timezone: string;
}

export interface InviteAcceptResponse {
  linked: boolean;
  child_user: UserResponse;
  child_profile: ChildProfileResponse;
}

export async function getHealth(): Promise<{ status: string; app?: string }> {
  const response = await fetch(`${API_BASE}/health`);
  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }
  return response.json();
}

export async function completeOnboarding(
  payload: OnboardingRequest
): Promise<OnboardingResponse> {
  const response = await fetch(`${API_BASE}/onboarding`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Onboarding failed (${response.status}): ${errorText}`);
  }

  return response.json();
}

export async function acceptInvite(
  payload: InviteAcceptRequest
): Promise<InviteAcceptResponse> {
  const response = await fetch(`${API_BASE}/invites/accept`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Invite accept failed (${response.status}): ${errorText}`);
  }

  return response.json();
}

export interface MissionItem {
  id: number | string;
  title?: string;
  name?: string;
  description?: string;
  domain?: string;
  age_group?: AgeGroup | string;
  content?: Record<string, unknown>;
}

export interface MissionAttemptPayload {
  child_id: string;
  mission_id: string | number;
  score_0_4: number;
  used_fallback: boolean;
  self_initiated: boolean;
  liked?: boolean | null;
}

export async function getMissions(params: {
  ageGroup: AgeGroup | string;
  env?: DefaultEnv | string;
}): Promise<MissionItem[]> {
  const query = new URLSearchParams({ age_group: String(params.ageGroup) });
  if (params.env) {
    query.set("env", String(params.env));
  }
  const response = await fetch(`${API_BASE}/missions?${query.toString()}`);
  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Missions load failed (${response.status}): ${errorText}`);
  }
  const data = await response.json();
  return Array.isArray(data) ? data : (data.items ?? data.missions ?? []);
}

export async function createMissionAttempt(
  payload: MissionAttemptPayload
): Promise<unknown> {
  const response = await fetch(`${API_BASE}/missions/attempts`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Mission attempt failed (${response.status}): ${errorText}`);
  }
  return response.json();
}
