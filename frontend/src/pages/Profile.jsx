import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  Calendar,
  Camera,
  CheckCircle2,
  Loader2,
  Lock,
  Mail,
  Save,
  Shield,
  User,
  X,
} from "lucide-react";
import AlertBanner from "../components/common/AlertBanner";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../services/api";
import { authService } from "../services/authService";

export default function Profile() {
  const { user, setUser } = useAuth();
  const avatarInputRef = useRef(null);

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [email, setEmail] = useState(user?.email || "");
  const [avatarUrl, setAvatarUrl] = useState("");
  const [uploadingAvatar, setUploadingAvatar] = useState(false);

  const [showPasswordForm, setShowPasswordForm] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    setFullName(user?.full_name || "");
    setEmail(user?.email || "");
  }, [user]);

  useEffect(() => {
    let active = true;
    let currentObjUrl = "";
    const loadAvatar = async () => {
      if (!user?.has_avatar) {
        setAvatarUrl("");
        return;
      }
      try {
        const url = await authService.fetchAvatarUrl();
        if (active) {
          currentObjUrl = url;
          setAvatarUrl(url);
        } else {
          URL.revokeObjectURL(url);
        }
      } catch {
        if (active) setAvatarUrl("");
      }
    };
    loadAvatar();
    return () => {
      active = false;
      if (currentObjUrl) URL.revokeObjectURL(currentObjUrl);
    };
  }, [user?.has_avatar, user?.avatar_filename]);

  const handleAvatarChange = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setError("");
    setSuccess("");
    setUploadingAvatar(true);
    try {
      const updatedUser = await authService.uploadAvatar(file);
      setUser(updatedUser);
      setSuccess("Profile picture updated successfully.");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to update profile picture."));
    } finally {
      setUploadingAvatar(false);
    }
  };

  const handleSaveChanges = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");

    if (fullName.trim().length < 2) {
      setError("Full name must be at least 2 characters.");
      return;
    }

    if (showPasswordForm && (currentPassword || newPassword || confirmPassword)) {
      if (!currentPassword || !newPassword) {
        setError("Please fill in your current and new password.");
        return;
      }
      if (newPassword.length < 8) {
        setError("New password must be at least 8 characters.");
        return;
      }
      if (newPassword !== confirmPassword) {
        setError("New password and confirmation do not match.");
        return;
      }
    }

    setSaving(true);
    try {
      const updatedUser = await authService.updateProfile({
        full_name: fullName.trim(),
        email: email.trim(),
      });
      setUser(updatedUser);

      if (showPasswordForm && currentPassword && newPassword) {
        await authService.changePassword({
          current_password: currentPassword,
          new_password: newPassword,
        });
        setCurrentPassword("");
        setNewPassword("");
        setConfirmPassword("");
        setShowPasswordForm(false);
      }

      setSuccess("Profile changes saved successfully.");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to save profile changes."));
    } finally {
      setSaving(false);
    }
  };

  const handleCancel = () => {
    setFullName(user?.full_name || "");
    setEmail(user?.email || "");
    setCurrentPassword("");
    setNewPassword("");
    setConfirmPassword("");
    setShowPasswordForm(false);
    setError("");
    setSuccess("");
  };

  const memberDate = user?.created_at
    ? new Date(user.created_at).toLocaleDateString(undefined, {
        year: "numeric",
        month: "short",
        day: "2-digit",
      })
    : "Not Available";

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-teal-600 text-white flex items-center justify-center shadow-xs">
          <User className="w-5 h-5" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">My Profile</h1>
          <p className="text-sm text-slate-500">
            View and manage your account information.
          </p>
        </div>
      </div>

      <AlertBanner type="error" message={error} onDismiss={() => setError("")} />
      <AlertBanner type="success" message={success} onDismiss={() => setSuccess("")} />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Account Summary Card */}
        <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5">
          <div className="rounded-xl bg-teal-50/70 p-6 flex flex-col items-center text-center mb-4">
            <div className="relative">
              <div className="w-24 h-24 rounded-full bg-teal-600 text-white flex items-center justify-center overflow-hidden border-4 border-white shadow-sm">
                {uploadingAvatar ? (
                  <Loader2 className="w-7 h-7 animate-spin" />
                ) : avatarUrl ? (
                  <img
                    src={avatarUrl}
                    alt={user?.full_name || "Profile picture"}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <User className="w-11 h-11" />
                )}
              </div>

              <input
                ref={avatarInputRef}
                type="file"
                accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                onChange={handleAvatarChange}
                className="hidden"
              />
              <button
                type="button"
                onClick={() => avatarInputRef.current?.click()}
                disabled={uploadingAvatar}
                className="absolute bottom-0 right-0 w-8 h-8 rounded-full bg-teal-700 hover:bg-teal-800 text-white border-2 border-white flex items-center justify-center shadow-xs transition cursor-pointer"
                title="Update profile picture"
                aria-label="Update profile picture"
              >
                <Camera className="w-3.5 h-3.5" />
              </button>
            </div>

            <h2 className="mt-3 text-lg font-bold text-slate-900">
              {user?.full_name || "User"}
            </h2>
          </div>

          <dl className="divide-y divide-slate-100 text-xs">
            <div className="py-3 flex items-center justify-between gap-2">
              <dt className="flex items-center gap-2 text-slate-500">
                <Mail className="w-4 h-4" />
                <span>Email</span>
              </dt>
              <dd className="font-medium text-slate-800 truncate">{user?.email}</dd>
            </div>
            <div className="py-3 flex items-center justify-between gap-2">
              <dt className="flex items-center gap-2 text-slate-500">
                <Shield className="w-4 h-4" />
                <span>Role</span>
              </dt>
              <dd>
                <span className="px-2.5 py-0.5 rounded-md bg-sky-50 text-sky-700 font-semibold">
                  {user?.role || "User"}
                </span>
              </dd>
            </div>
            <div className="py-3 flex items-center justify-between gap-2">
              <dt className="flex items-center gap-2 text-slate-500">
                <Activity className="w-4 h-4" />
                <span>Account Status</span>
              </dt>
              <dd>
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-semibold">
                  <CheckCircle2 className="w-3 h-3" />
                  {user?.status || "Active"}
                </span>
              </dd>
            </div>
            <div className="py-3 flex items-center justify-between gap-2">
              <dt className="flex items-center gap-2 text-slate-500">
                <Calendar className="w-4 h-4" />
                <span>Member Since</span>
              </dt>
              <dd className="font-medium text-slate-800">{memberDate}</dd>
            </div>
          </dl>
        </div>

        {/* Right Edit Form */}
        <form onSubmit={handleSaveChanges} className="lg:col-span-8 space-y-5">
          <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 space-y-4">
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Personal Information
              </h2>
              <p className="text-xs text-slate-500">
                Update your personal details and account email.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-12 items-center gap-3">
              <label className="sm:col-span-3 text-xs font-semibold text-slate-700">
                Full Name
              </label>
              <div className="sm:col-span-9 relative">
                <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type="text"
                  required
                  minLength={2}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-12 items-center gap-3">
              <label className="sm:col-span-3 text-xs font-semibold text-slate-700">
                Email Address
              </label>
              <div className="sm:col-span-9 relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
                />
              </div>
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200/80 shadow-xs p-5 space-y-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-bold text-slate-900">
                  Account Security
                </h2>
                <p className="text-xs text-slate-500">
                  Manage your password to keep your account secure.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setShowPasswordForm((prev) => !prev)}
                className="px-3.5 py-2 rounded-xl border border-teal-300 text-teal-700 hover:bg-teal-50 text-xs font-semibold transition cursor-pointer"
              >
                {showPasswordForm ? "Hide Password Fields" : "Change Password"}
              </button>
            </div>

            {!showPasswordForm ? (
              <div className="grid grid-cols-1 sm:grid-cols-12 items-center gap-3">
                <span className="sm:col-span-3 text-xs font-semibold text-slate-700">
                  Password
                </span>
                <div className="sm:col-span-9 relative">
                  <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="password"
                    value="••••••••••••"
                    readOnly
                    className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-200 bg-slate-50 text-sm text-slate-500"
                  />
                </div>
              </div>
            ) : (
              <div className="space-y-3 pt-2 border-t border-slate-100">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Current Password
                  </label>
                  <input
                    type="password"
                    value={currentPassword}
                    onChange={(e) => setCurrentPassword(e.target.value)}
                    placeholder="Enter current password"
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
                  />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      New Password (min 8 characters)
                    </label>
                    <input
                      type="password"
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      placeholder="Enter new password"
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Confirm New Password
                    </label>
                    <input
                      type="password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder="Confirm new password"
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500"
                    />
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="flex items-center gap-3">
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-60 text-white text-sm font-semibold shadow-xs transition cursor-pointer"
            >
              {saving ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Save className="w-4 h-4" />
              )}
              <span>{saving ? "Saving..." : "Save Changes"}</span>
            </button>

            <button
              type="button"
              onClick={handleCancel}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-sm font-medium transition cursor-pointer"
            >
              <X className="w-4 h-4" />
              <span>Cancel</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
