import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import { ProtectedRoute } from "@/auth/protected-route";
import { AppShell } from "@/components/app-shell";
const DashboardPage = lazy(() => import("@/pages/dashboard").then((module) => ({ default: module.DashboardPage })));
const HistoryPage = lazy(() => import("@/pages/history").then((module) => ({ default: module.HistoryPage })));
const PatientsPage = lazy(() => import("@/pages/patients").then((module) => ({ default: module.PatientsPage })));
const SettingsPage = lazy(() => import("@/pages/settings").then((module) => ({ default: module.SettingsPage })));
const UploadPage = lazy(() => import("@/pages/upload").then((module) => ({ default: module.UploadPage })));
const DocumentDetailsPage = lazy(() => import("@/pages/document-details").then((module) => ({ default: module.DocumentDetailsPage })));
const ClinicalAnalysisPage = lazy(() => import("@/pages/clinical-analysis").then((module) => ({ default: module.ClinicalAnalysisPage })));
const PolicyInterpretationPage = lazy(() => import("@/pages/policy-interpretation").then((module) => ({ default: module.PolicyInterpretationPage })));
const PriorAuthDraftPage = lazy(() => import("@/pages/prior-auth-draft").then((module) => ({ default: module.PriorAuthDraftPage })));
const LoginPage = lazy(() => import("@/pages/login").then((module) => ({ default: module.LoginPage })));
const UnauthorizedPage = lazy(() => import("@/pages/unauthorized").then((module) => ({ default: module.UnauthorizedPage })));
const WorkflowPage = lazy(() => import("@/pages/workflow").then((module) => ({ default: module.WorkflowPage })));
const PoliciesPage = lazy(() => import("@/pages/policies").then((module) => ({ default: module.PoliciesPage })));
const AuthorizationsPage = lazy(() => import("@/pages/authorizations").then((module) => ({ default: module.AuthorizationsPage })));
const AppealsPage = lazy(() => import("@/pages/appeals").then((module) => ({ default: module.AppealsPage })));
const UsersPage = lazy(() => import("@/pages/users").then((module) => ({ default: module.UsersPage })));
const AIPredictionPage = lazy(() => import("@/pages/ai-prediction").then((module) => ({ default: module.AIPredictionPage })));

export default function App() {
  return <Suspense fallback={<div className="grid min-h-screen place-items-center text-sm text-slate-500">Loading application…</div>}><Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/unauthorized" element={<UnauthorizedPage />} />
      <Route element={<ProtectedRoute><AppShell /></ProtectedRoute>}>
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/analytics" element={<DashboardPage />} />
        <Route path="/workflow/:id" element={<WorkflowPage />} />
        <Route path="/authorizations" element={<AuthorizationsPage />} />
        <Route path="/appeals" element={<AppealsPage />} />
        <Route path="/policies" element={<PoliciesPage />} />
        <Route path="/users" element={<ProtectedRoute roles={["admin"]}><UsersPage /></ProtectedRoute>} />
        <Route path="/patients" element={<PatientsPage />} />
        <Route path="/upload" element={<ProtectedRoute roles={["admin", "provider", "reviewer"]}><UploadPage /></ProtectedRoute>} />
        <Route path="/documents/:id" element={<ProtectedRoute><DocumentDetailsPage /></ProtectedRoute>} />
        <Route path="/documents/:id/analysis" element={<ProtectedRoute><ClinicalAnalysisPage /></ProtectedRoute>} />
        <Route path="/documents/:id/policy" element={<ProtectedRoute><PolicyInterpretationPage /></ProtectedRoute>} />
        <Route path="/documents/:id/draft" element={<ProtectedRoute><PriorAuthDraftPage /></ProtectedRoute>} />
        <Route path="/documents/:id/ai-prediction" element={<ProtectedRoute><AIPredictionPage /></ProtectedRoute>} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/settings" element={<ProtectedRoute roles={["admin"]}><SettingsPage /></ProtectedRoute>} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Route>
    </Routes></Suspense>;
}
