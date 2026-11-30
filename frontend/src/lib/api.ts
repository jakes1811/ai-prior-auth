const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

export type Role = "admin" | "provider" | "reviewer" | "auditor";

export interface AuthenticatedUser {
  id: number;
  full_name: string;
  email: string;
  role: Role;
  is_active: boolean;
  created_at: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
}

export type DocumentStatus = "uploaded" | "processing" | "extracted" | "failed";

export interface PatientOption { id: number; first_name: string; last_name: string; mrn: string; }
export interface Patient extends PatientOption { dob: string; gender: string; insurance_provider: string; created_at: string; }
export interface Policy { id: number; payer: string; title: string; category: string; source: string; created_at: string; }
export interface PriorAuthorization { id: number; patient_id: number; provider_id: number; status: string; diagnosis_code: string; procedure_code: string; approval_probability: number | null; created_at: string; updated_at: string; }
export interface Appeal { id: number; authorization_id: number; appeal_text: string; status: string; created_at: string; }
export interface DocumentRecord {
  id: number; patient_id: number; filename: string; original_filename: string; mime_type: string; size: number;
  storage_path: string; text_path: string | null; status: DocumentStatus; uploaded_by: number | null;
  uploaded_at: string; extracted_at: string | null; page_count: number | null; word_count: number | null;
  extraction_confidence: number | null; extraction_error: string | null;
  patient: PatientOption; uploader: { id: number; full_name: string } | null;
}
export interface DocumentText { document_id: number; text: string; page_count: number | null; word_count: number | null; extracted_at: string | null; confidence: number | null; }
export type ClinicalValue = string | number | boolean | null | Record<string, unknown>;
export interface ClinicalAnalysisResult { patient_summary?: string | null; chief_complaint?: string | null; diagnoses?: ClinicalValue[] | null; symptoms?: ClinicalValue[] | null; medications?: ClinicalValue[] | null; procedures?: ClinicalValue[] | null; allergies?: ClinicalValue[] | null; lab_results?: ClinicalValue[] | null; imaging?: ClinicalValue[] | null; treatment_history?: ClinicalValue[] | null; medical_necessity?: string | null; missing_documentation?: ClinicalValue[] | null; confidence?: number | null; }
export interface ClinicalAnalysis { id: number; document_id: number; summary_json: ClinicalAnalysisResult; model?: string | null; created_at?: string | null; processing_time?: number | null; }
export interface RAGCitation { section: string; page: number; excerpt: string; }
export interface RAGResult { payer: string; policy_name: string; meets_medical_necessity: boolean; overall_confidence: number; matched_requirements: string[]; missing_requirements: string[]; recommended_documents: string[]; medical_necessity_summary: string; policy_citations: RAGCitation[]; }
export interface RAGAnalysis { id: number; document_id: number; payer: string; response_json: RAGResult; retrieved_chunks: Array<Record<string, unknown>>; processing_time: number; created_at: string; }
export interface CodeSuggestion { code: string; description: string; }
export interface PriorAuthDraftContent { patient_summary: string; medical_necessity: string; clinical_justification: string; recommended_icd10: CodeSuggestion[]; recommended_cpt: CodeSuggestion[]; supporting_documents: string[]; authorization_notes: string; provider_checklist: string[]; }
export interface PriorAuthDraft { id: number; document_id: number; draft_json: PriorAuthDraftContent; version: number; created_at: string; }
export interface AIInsightResult { approval_probability: number; confidence: "Low" | "Medium" | "High"; risk_level: "Low" | "Medium" | "High"; approval_summary: string; missing_documents: string[]; recommended_documents: string[]; missing_clinical_information: string[]; recommendations: string[]; policy_gaps: string[]; possible_denial_reasons: string[]; supporting_strengths: string[]; ai_reasoning: string[]; next_best_actions: string[]; policy_citations: RAGCitation[]; }
export interface ApprovalPrediction { id: number; patient_id: number; document_id: number; draft_id: number; prediction_json: AIInsightResult; approval_probability: number; confidence: string; risk_level: string; created_at: string; created_by: number; }
export interface WorkflowEvent { id: number; previous_status: string | null; current_status: string; actor_id: number | null; actor_role: string; notes: string | null; reason: string | null; metadata_json: Record<string, unknown>; timestamp: string; }
export interface WorkflowComment { id: number; author_id: number; author_role: string; comment: string; workflow_stage: string; created_at: string; }
export interface Workflow { id: number; authorization_id: number; current_status: string; previous_status: string | null; assigned_reviewer_id: number | null; created_at: string; updated_at: string; events: WorkflowEvent[]; comments: WorkflowComment[]; }
export interface DashboardMetric { value: number | null; label: string; }
export interface DashboardActivity { id: number; action: string; resource: string; timestamp: string; user_name: string | null; }
export interface DashboardAuthorization { id: number; patient_id: number; patient_name: string; insurance_provider: string; procedure_code: string; status: string; created_at: string; updated_at: string; assigned_reviewer: string | null; document_id: number | null; draft_document_id: number | null; }
export interface DashboardData {
  metrics: Record<string, DashboardMetric>; approval_status_distribution: Array<{ name: string; value: number }>;
  daily_authorization_requests: Array<{ date: string; count: number }>; documents_processed: Array<{ date: string; count: number }>;
  insurance_provider_distribution: Array<{ name: string; value: number }>; clinical_analysis_activity: Array<{ date: string; count: number }>;
  recent_authorizations: DashboardAuthorization[]; recent_uploads: Array<{ id: number; filename: string; patient_name: string; status: string; uploaded_at: string; document_id: number }>;
  recent_activity: DashboardActivity[]; notifications: DashboardActivity[]; unread_notification_count: number;
  search_results: Array<{ id: number; kind: string; title: string; subtitle: string; href: string }>;
}
interface ApiPage<T> { items: T[]; total: number; offset: number; limit: number; }

async function request<T>(path: string, init: RequestInit = {}, token?: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: { ...(init.headers ?? {}), ...(token ? { Authorization: `Bearer ${token}` } : {}) },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(body.detail ?? "Request failed");
  }
  return response.status === 204 ? (undefined as T) : (response.json() as Promise<T>);
}

export function loginRequest(email: string, password: string) {
  return request<TokenPair>("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ username: email, password }),
  });
}

export function getCurrentUser(accessToken: string) {
  return request<AuthenticatedUser>("/auth/me", {}, accessToken);
}

export function refreshToken(refresh_token: string) {
  return request<TokenPair>("/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token }) });
}

export function logoutRequest(accessToken: string, refresh_token: string) {
  return request<void>("/auth/logout", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token }) }, accessToken);
}

export function getPatients(accessToken: string) { return request<ApiPage<PatientOption>>("/patients?limit=100", {}, accessToken); }
export function listPatients(accessToken: string, query = "") { return request<ApiPage<Patient>>(`/patients?limit=100${query}`, {}, accessToken); }
export function createPatient(accessToken: string, payload: Omit<Patient, "id" | "created_at">) { return request<Patient>("/patients", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }, accessToken); }
export function updatePatient(accessToken: string, id: number, payload: Partial<Omit<Patient, "id" | "created_at">>) { return request<Patient>(`/patients/${id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }, accessToken); }
export function deletePatient(accessToken: string, id: number) { return request<void>(`/patients/${id}`, { method: "DELETE" }, accessToken); }
export function listPolicies(accessToken: string, query = "") { return request<ApiPage<Policy>>(`/policies?limit=100${query}`, {}, accessToken); }
export function createPolicy(accessToken: string, payload: Omit<Policy, "id" | "created_at">) { return request<Policy>("/policies", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }, accessToken); }
export function deletePolicy(accessToken: string, id: number) { return request<void>(`/policies/${id}`, { method: "DELETE" }, accessToken); }
export function listAuthorizations(accessToken: string, query = "") { return request<ApiPage<PriorAuthorization>>(`/prior-authorizations?limit=100${query}`, {}, accessToken); }
export function createAuthorization(accessToken: string, payload: Omit<PriorAuthorization, "id" | "created_at" | "updated_at" | "provider_id"> & { provider_id?: number }) { return request<PriorAuthorization>("/prior-authorizations", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }, accessToken); }
export function updateAuthorization(accessToken: string, id: number, payload: Partial<Omit<PriorAuthorization, "id" | "patient_id" | "provider_id" | "created_at" | "updated_at">>) { return request<PriorAuthorization>(`/prior-authorizations/${id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }, accessToken); }
export function deleteAuthorization(accessToken: string, id: number) { return request<void>(`/prior-authorizations/${id}`, { method: "DELETE" }, accessToken); }
export function listAppeals(accessToken: string, query = "") { return request<ApiPage<Appeal>>(`/appeals?limit=100${query}`, {}, accessToken); }
export function createAppeal(accessToken: string, payload: Omit<Appeal, "id" | "created_at">) { return request<Appeal>("/appeals", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }, accessToken); }
export function updateAppeal(accessToken: string, id: number, payload: Partial<Omit<Appeal, "id" | "authorization_id" | "created_at">>) { return request<Appeal>(`/appeals/${id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }, accessToken); }
export function deleteAppeal(accessToken: string, id: number) { return request<void>(`/appeals/${id}`, { method: "DELETE" }, accessToken); }
export function listUsers(accessToken: string, query = "") { return request<ApiPage<AuthenticatedUser>>(`/users?limit=100${query}`, {}, accessToken); }
export function updateUser(accessToken: string, id: number, payload: Partial<Pick<AuthenticatedUser, "full_name" | "email" | "role" | "is_active">>) { return request<AuthenticatedUser>(`/users/${id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }, accessToken); }
export function deactivateUser(accessToken: string, id: number) { return request<void>(`/users/${id}`, { method: "DELETE" }, accessToken); }
export function uploadPolicyPdf(accessToken: string, file: File, payer: string, title: string, category: string) { const body = new FormData(); body.append("file", file); body.append("payer", payer); body.append("title", title); body.append("category", category); return request<{ id: number }>("/policies/upload", { method: "POST", body }, accessToken); }
export function indexPolicies(accessToken: string) { return request<Record<string, number>>("/policies/index", { method: "POST" }, accessToken); }
export function getDashboard(accessToken: string, query = "") { return request<DashboardData>(`/dashboard${query}`, {}, accessToken); }
export function getDocuments(accessToken: string, query = "") { return request<ApiPage<DocumentRecord>>(`/documents${query}`, {}, accessToken); }
export function getDocument(accessToken: string, id: number) { return request<DocumentRecord>(`/documents/${id}`, {}, accessToken); }
export function getDocumentText(accessToken: string, id: number) { return request<DocumentText>(`/documents/${id}/text`, {}, accessToken); }
export function deleteDocument(accessToken: string, id: number) { return request<void>(`/documents/${id}`, { method: "DELETE" }, accessToken); }
export function extractDocument(accessToken: string, id: number) { return request<DocumentRecord>(`/documents/${id}/extract`, { method: "POST" }, accessToken); }
export function analyzeDocument(accessToken: string, id: number) { return request<ClinicalAnalysis>(`/analysis/${id}`, { method: "POST" }, accessToken); }
export function getClinicalAnalysis(accessToken: string, id: number) { return request<ClinicalAnalysis>(`/analysis/${id}`, {}, accessToken); }
export function deleteClinicalAnalysis(accessToken: string, id: number) { return request<void>(`/analysis/${id}`, { method: "DELETE" }, accessToken); }
export function runPolicyInterpretation(accessToken: string, id: number) { return request<RAGAnalysis>(`/rag/analyze/${id}`, { method: "POST" }, accessToken); }
export function getPolicyInterpretation(accessToken: string, id: number) { return request<RAGAnalysis>(`/rag/result/${id}`, {}, accessToken); }
export function generatePriorAuthDraft(accessToken: string, id: number) { return request<PriorAuthDraft>(`/prior-auth/generate/${id}`, { method: "POST" }, accessToken); }
export function getPriorAuthDraft(accessToken: string, id: number) { return request<{ latest: PriorAuthDraft; history: PriorAuthDraft[] }>(`/prior-auth/${id}`, {}, accessToken); }
export function generateAIInsights(accessToken: string, id: number, regenerate = false) { return request<ApprovalPrediction>(`/ai/predict/${id}${regenerate ? "?regenerate=true" : ""}`, { method: "POST" }, accessToken); }
export function getAIInsights(accessToken: string, id: number) { return request<ApprovalPrediction>(`/ai/prediction/${id}`, {}, accessToken); }
export function getWorkflow(accessToken: string, id: number) { return request<Workflow>(`/workflow/${id}`, {}, accessToken); }
export function advanceWorkflow(accessToken: string, id: number, status: string, notes?: string) { return request<Workflow>(`/workflow/${id}/advance`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status, notes }) }, accessToken); }
export function addWorkflowComment(accessToken: string, id: number, comment: string) { return request<Workflow>(`/workflow/${id}/comment`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ comment }) }, accessToken); }
export function savePriorAuthDraft(accessToken: string, id: number, draft_json: PriorAuthDraftContent) { return request<PriorAuthDraft>(`/prior-auth/${id}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ draft_json }) }, accessToken); }
export async function exportPriorAuthPdf(accessToken: string, id: number) { const response = await fetch(`${API_BASE_URL}/prior-auth/${id}/export/pdf`, { headers: { Authorization: `Bearer ${accessToken}` } }); if (!response.ok) throw new Error("PDF export failed"); return response.blob(); }
export async function getDocumentContent(accessToken: string, id: number): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/documents/${id}/content`, { headers: { Authorization: `Bearer ${accessToken}` } });
  if (!response.ok) throw new Error("Document preview is unavailable");
  return response.blob();
}

export function uploadDocument(accessToken: string, patientId: number, file: File, onProgress: (progress: number) => void): Promise<DocumentRecord> {
  return new Promise((resolve, reject) => {
    const body = new FormData(); body.append("patient_id", String(patientId)); body.append("file", file);
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE_URL}/documents/upload`);
    xhr.setRequestHeader("Authorization", `Bearer ${accessToken}`);
    xhr.upload.onprogress = (event) => { if (event.lengthComputable) onProgress(Math.round((event.loaded / event.total) * 100)); };
    xhr.onerror = () => reject(new Error("Network error while uploading document"));
    xhr.onload = () => {
      const payload = JSON.parse(xhr.responseText || "{}");
      if (xhr.status >= 200 && xhr.status < 300) resolve(payload as DocumentRecord);
      else reject(new Error(payload.detail ?? "Document upload failed"));
    };
    xhr.send(body);
  });
}
