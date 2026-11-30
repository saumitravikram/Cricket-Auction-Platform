"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import api from "@/lib/api";
import { useAuthStore } from "@/store/auth";
import { SPECIALITIES } from "@/components/PlayerStats";

export default function OnboardingPage() {
  const router = useRouter();
  const { user, setAuth, token } = useAuthStore();
  const [step, setStep] = useState(1);
  const [form, setForm] = useState({
    phone: "",
    matches_played: "",
    runs_scored: "",
    wickets_taken: "",
    speciality: "",
  });
  const [photo, setPhoto] = useState<File | null>(null);
  const [photoPreview, setPhotoPreview] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handlePhotoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setPhoto(file);
      setPhotoPreview(URL.createObjectURL(file));
    }
  };

  const handleSubmit = async () => {
    setLoading(true);
    setError("");
    try {
      // Upload photo first if selected
      if (photo) {
        const fd = new FormData();
        fd.append("file", photo);
        const photoRes = await api.post("/auth/upload-photo", fd);
        if (token && user) {
          setAuth({ ...user, profile_photo: photoRes.data.profile_photo }, token);
        }
      }

      // Save onboarding data
      const { data } = await api.patch("/auth/onboard", {
        phone: form.phone || null,
        matches_played: form.matches_played === "" ? null : parseInt(form.matches_played, 10),
        runs_scored: form.runs_scored === "" ? null : parseInt(form.runs_scored, 10),
        wickets_taken: form.wickets_taken === "" ? null : parseInt(form.wickets_taken, 10),
        speciality: form.speciality || null,
      });

      if (token) setAuth(data, token);
      router.push("/dashboard");
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setError(msg || "Failed to save profile");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <div className="card w-full max-w-lg">
        <h1 className="text-2xl font-bold mb-2">Complete Your Profile</h1>
        <p className="text-gray-500 text-sm mb-6">
          Tell us about your cricket skills to get started.
        </p>

        {error && (
          <div className="bg-red-500/20 border border-red-500/30 text-red-400 rounded-lg p-3 mb-4 text-sm">
            {error}
          </div>
        )}

        {step === 1 && (
          <div className="space-y-4">
            <div>
              <label className="label">Profile Photo</label>
              <div className="flex items-center gap-4">
                <div className="w-20 h-20 rounded-full bg-gray-800 border-2 border-dashed border-gray-600 flex items-center justify-center overflow-hidden">
                  {photoPreview ? (
                    <img src={photoPreview} alt="preview" className="w-full h-full object-cover" />
                  ) : (
                    <span className="text-gray-500 text-2xl">📷</span>
                  )}
                </div>
                <input
                  type="file"
                  accept="image/*"
                  onChange={handlePhotoChange}
                  className="text-sm text-gray-400"
                />
              </div>
            </div>
            <div>
              <label className="label">Phone Number (optional)</label>
              <input
                type="tel"
                className="input"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                placeholder="+91 98765 43210"
              />
            </div>
            <button className="btn-primary w-full" onClick={() => setStep(2)}>
              Next: Cricket Stats
            </button>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-6">
            <div>
              <label className="label">Player Speciality</label>
              <select
                className="input"
                value={form.speciality}
                onChange={(e) => setForm({ ...form, speciality: e.target.value })}
              >
                <option value="">Select…</option>
                {SPECIALITIES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-3 gap-3">
              {([
                ["matches_played", "Matches"],
                ["runs_scored", "Runs scored"],
                ["wickets_taken", "Wickets taken"],
              ] as const).map(([key, label]) => (
                <div key={key}>
                  <label className="label">{label}</label>
                  <input
                    className="input"
                    type="number"
                    min={0}
                    value={form[key]}
                    onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                  />
                </div>
              ))}
            </div>
            <div className="flex gap-3">
              <button className="btn-secondary flex-1" onClick={() => setStep(1)}>
                Back
              </button>
              <button className="btn-primary flex-1" onClick={handleSubmit} disabled={loading}>
                {loading ? "Saving..." : "Complete Setup"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
