import { FormEvent, useEffect, useState } from "react";
import WebApp from "@twa-dev/sdk";
import {
  acceptInvite,
  AgeGroup,
  completeOnboarding,
  DefaultEnv,
  getHealth,
  InviteAcceptResponse,
  OnboardingResponse,
  UserRole,
  createMissionAttempt,
  getMissions,
  type MissionItem,
} from "@/api/client";

const ONBOARDING_STORAGE_KEY = "mp_onboarding_state";
const LINKED_STORAGE_KEY = "mp_linked_child_state";

function loadSaved<T>(key: string): T | null {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}

export default function App() {
  const [apiStatus, setApiStatus] = useState<string>("Checking...");
  const [mode, setMode] = useState<UserRole>("parent");
  const [timezone, setTimezone] = useState<string>("Asia/Almaty");

  // Состояние онбординга родителя
  const [nickname, setNickname] = useState<string>("");
  const [ageGroup, setAgeGroup] = useState<AgeGroup>("6-8");
  const [defaultEnv, setDefaultEnv] = useState<DefaultEnv>("home");
  const [onboardingData, setOnboardingData] = useState<OnboardingResponse | null>(() =>
    loadSaved<OnboardingResponse>(ONBOARDING_STORAGE_KEY)
  );

  // Состояние привязки ребёнка по коду
  const [inviteCode, setInviteCode] = useState<string>("");
  const [childTgId, setChildTgId] = useState<string>("987654321");
  const [linkedData, setLinkedData] = useState<InviteAcceptResponse | null>(() =>
    loadSaved<InviteAcceptResponse>(LINKED_STORAGE_KEY)
  );
  const [missions, setMissions] = useState<MissionItem[]>([]);
  const [completedMissionIds, setCompletedMissionIds] = useState<Record<string, boolean>>({});


  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    WebApp.ready();
    WebApp.expand();

    const detectedTz = Intl.DateTimeFormat().resolvedOptions().timeZone;
    if (detectedTz) {
      setTimezone(detectedTz);
    }

    const tgUser = WebApp.initDataUnsafe?.user;
    if (tgUser?.id) {
      setChildTgId(String(tgUser.id));
    }

    getHealth()
      .then((data) => setApiStatus(JSON.stringify(data)))
      .catch(() => setApiStatus("API unavailable"));
  }, []);

  useEffect(() => {
    const ageGroup = linkedData?.child_profile?.age_group;
    const env = linkedData?.child_profile?.default_env;
    if (!linkedData?.linked || !ageGroup) {
      setMissions([]);
      return;
    }

    let cancelled = false;
    getMissions({ ageGroup, env })
      .then((items: MissionItem[]) => {
        if (!cancelled) {
          setMissions(items);
        }
      })
      .catch((err: unknown) => {
        console.error(err);
        if (!cancelled) {
          setMissions([]);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [
    linkedData?.linked,
    linkedData?.child_profile?.age_group,
    linkedData?.child_profile?.default_env,
  ]);


  async function handleParentSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    const trimmedNickname = nickname.trim();
    if (!trimmedNickname) {
      setError("Введите имя или никнейм ребёнка");
      return;
    }

    const tgUserId = WebApp.initDataUnsafe?.user?.id ?? 123456789;

    setSubmitting(true);
    try {
      const result = await completeOnboarding({
        telegram_id: tgUserId,
        role: "parent",
        timezone: timezone.trim() || "Asia/Almaty",
        child: {
          nickname: trimmedNickname,
          age_group: ageGroup,
          default_env: defaultEnv,
        },
      });

      setOnboardingData(result);
      localStorage.setItem(ONBOARDING_STORAGE_KEY, JSON.stringify(result));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ошибка отправки онбординга");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleChildInviteSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    const normalizedCode = inviteCode.trim().toUpperCase();
    if (!normalizedCode) {
      setError("Введите код приглашения (например, MP310D)");
      return;
    }

    const parsedTgId = Number(childTgId.trim());
    if (!Number.isInteger(parsedTgId) || parsedTgId <= 0) {
      setError("Укажите корректный Telegram ID ребёнка");
      return;
    }

    setSubmitting(true);
    try {
      const result = await acceptInvite({
        invite_code: normalizedCode,
        telegram_id: parsedTgId,
        timezone: timezone.trim() || "Asia/Almaty",
      });

      setLinkedData(result);
      localStorage.setItem(LINKED_STORAGE_KEY, JSON.stringify(result));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось привязать код");
    } finally {
      setSubmitting(false);
    }
  }

  function handleResetParent() {
    localStorage.removeItem(ONBOARDING_STORAGE_KEY);
    setOnboardingData(null);
    setError(null);
  }

  function handleResetChild() {
    localStorage.removeItem(LINKED_STORAGE_KEY);
    setLinkedData(null);
    setError(null);
  }

  return (
    <main style={{ padding: 16, fontFamily: "system-ui, sans-serif", maxWidth: 480 }}>
      <h1>MY PATH — SPORT QUEST</h1>
      <p>
        <strong>Backend:</strong> {apiStatus}
      </p>

      <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
        <button
          type="button"
          onClick={() => {
            setMode("parent");
            setError(null);
          }}
          style={{ padding: "8px 12px", fontWeight: mode === "parent" ? 700 : 400 }}
        >
          Родитель (создать код)
        </button>
        <button
          type="button"
          onClick={() => {
            setMode("child");
            setError(null);
          }}
          style={{ padding: "8px 12px", fontWeight: mode === "child" ? 700 : 400 }}
        >
          Ребёнок (ввести код)
        </button>
      </div>

      {mode === "parent" ? (
        onboardingData?.onboarding_completed ? (
          <section style={{ border: "1px solid #ccc", borderRadius: 8, padding: 12 }}>
            <h2>Онбординг завершён</h2>
            <p>
              <strong>Пользователь:</strong> {onboardingData.user.role} (TG ID:{" "}
              {onboardingData.user.telegram_id})
            </p>
            <p>
              <strong>Ребёнок:</strong> {onboardingData.child_profile.nickname} (
              {onboardingData.child_profile.age_group}, {onboardingData.child_profile.default_env})
            </p>
            <p>
              <strong>Invite Code:</strong> <code>{onboardingData.child_profile.invite_code}</code>
            </p>
            <button type="button" onClick={handleResetParent}>
              Создать ещё один профиль
            </button>
          </section>
        ) : (
          <form onSubmit={handleParentSubmit} style={{ display: "grid", gap: 12 }}>
            <label>
              Часовой пояс:
              <input
                type="text"
                value={timezone}
                onChange={(e) => setTimezone(e.target.value)}
                style={{ display: "block", width: "100%", padding: 6 }}
              />
            </label>

            <label>
              Имя / никнейм ребёнка:
              <input
                type="text"
                placeholder="Например, Ramazan"
                value={nickname}
                onChange={(e) => setNickname(e.target.value)}
                style={{ display: "block", width: "100%", padding: 6 }}
              />
            </label>

            <label>
              Возрастная группа:
              <select
                value={ageGroup}
                onChange={(e) => setAgeGroup(e.target.value as AgeGroup)}
                style={{ display: "block", width: "100%", padding: 6 }}
              >
                <option value="6-8">6-8</option>
                <option value="9-11">9-11</option>
                <option value="12-14">12-14</option>
              </select>
            </label>

            <label>
              Локация по умолчанию:
              <select
                value={defaultEnv}
                onChange={(e) => setDefaultEnv(e.target.value as DefaultEnv)}
                style={{ display: "block", width: "100%", padding: 6 }}
              >
                <option value="home">home</option>
                <option value="yard">yard</option>
                <option value="park">park</option>
                <option value="gym">gym</option>
              </select>
            </label>

            {error && <p style={{ color: "crimson" }}>{error}</p>}

            <button type="submit" disabled={submitting} style={{ padding: 10 }}>
              {submitting ? "Отправка..." : "Завершить онбординг"}
            </button>
          </form>
        )
      ) : linkedData?.linked ? (
        <section style={{ border: "1px solid #ccc", borderRadius: 8, padding: 12 }}>
          <h2>Профиль привязан</h2>
          <p>
            <strong>Ребёнок:</strong> {linkedData.child_profile.nickname} (
            {linkedData.child_profile.age_group}, {linkedData.child_profile.default_env})
          </p>
          <p>
            <strong>Код приглашения:</strong> <code>{linkedData.child_profile.invite_code}</code>
          </p>
          <p>
            <strong>TG ID ребёнка:</strong> {linkedData.child_user.telegram_id}
          </p>
                <div style={{ marginTop: 12 }}>
                  <h4>Миссии дня</h4>
                  {missions.length === 0 ? (
                    <p>Миссии загружаются или пока недоступны.</p>
                  ) : (
                    missions.map((mission) => {
                      const key = String(mission.id);
                      const done = Boolean(completedMissionIds[key]);
                      const title =
                        mission.title ||
                        mission.name ||
                        (typeof mission.content?.title === "string"
                          ? mission.content.title
                          : `Миссия #${mission.id}`);
                      const desc =
                        mission.description ||
                        (typeof mission.content?.description === "string"
                          ? mission.content.description
                          : "");
                      return (
                        <div
                          key={key}
                          style={{
                            border: "1px solid #ddd",
                            borderRadius: 8,
                            padding: 10,
                            marginTop: 8,
                          }}
                        >
                          <div><strong>{title}</strong></div>
                          {desc ? <div style={{ fontSize: 13 }}>{desc}</div> : null}
                          <button
                            type="button"
                            disabled={done}
                            onClick={async () => {
                              const resolvedChildId =
                                linkedData.child_profile?.id ??
                                linkedData.child_profile?.child_user_id ??
                                linkedData.child_user?.id ?? "";
                              await createMissionAttempt({
      child_id: resolvedChildId,
      mission_id: mission.id,
      score_0_4: 4,
      used_fallback: false,
      self_initiated: true,
      liked: null,
    });
                              setCompletedMissionIds((prev) => ({ ...prev, [key]: true }));
                            }}
                            style={{ marginTop: 6 }}
                          >
                            {done ? "Выполнено ✓" : "Выполнено"}
                          </button>
                        </div>
                      );
                    })
                  )}
                </div>
          <button type="button" onClick={handleResetChild}>
            Ввести другой код
          </button>
        </section>
      ) : (
        <form onSubmit={handleChildInviteSubmit} style={{ display: "grid", gap: 12 }}>
          <label>
            Код приглашения (MPXXXX):
            <input
              type="text"
              placeholder="Например, MP310D"
              value={inviteCode}
              onChange={(e) => setInviteCode(e.target.value.toUpperCase())}
              style={{ display: "block", width: "100%", padding: 6 }}
            />
          </label>

          <label>
            Telegram ID ребёнка:
            <input
              type="text"
              value={childTgId}
              onChange={(e) => setChildTgId(e.target.value)}
              style={{ display: "block", width: "100%", padding: 6 }}
            />
          </label>

          {error && <p style={{ color: "crimson" }}>{error}</p>}

          <button type="submit" disabled={submitting} style={{ padding: 10 }}>
            {submitting ? "Привязка..." : "Привязать профиль"}
          </button>
        </form>
      )}
    </main>
  );
}
