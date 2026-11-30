import { type ChangeEvent, type DragEvent, useCallback, useEffect, useState } from "react";
import { FileImage, FileText, LoaderCircle, Search, Trash2, UploadCloud } from "lucide-react";
import { Link } from "react-router-dom";

import { useAuth } from "@/auth/use-auth";
import { Button } from "@/components/ui/button";
import {
  type DocumentRecord,
  type PatientOption,
  deleteDocument,
  getDocuments,
  getPatients,
  uploadDocument,
} from "@/lib/api";

const acceptedTypes = new Set([
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "image/png",
  "image/jpeg",
]);

const maxFileSize = 20 * 1024 * 1024;

function formatBytes(bytes: number) {
  return new Intl.NumberFormat(undefined, {
    style: "unit",
    unit: "megabyte",
    unitDisplay: "narrow",
    maximumFractionDigits: 1,
  }).format(bytes / 1024 / 1024);
}

function FileIcon({ mimeType }: { mimeType: string }) {
  return mimeType.startsWith("image/") ? (
    <FileImage className="text-emerald-600" />
  ) : (
    <FileText className="text-blue-600" />
  );
}

function isSupportedFile(file: File) {
  return (
    acceptedTypes.has(file.type) ||
    /\.(pdf|docx|png|jpe?g)$/i.test(file.name)
  );
}

export function UploadPage() {
  const { accessToken, user } = useAuth();

  // Provider/Admin can upload and delete.
  // Reviewer can only view documents.
  const canUpload = user?.role === "admin" || user?.role === "provider";

  const [patients, setPatients] = useState<PatientOption[]>([]);
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [patientId, setPatientId] = useState("");
  const [progress, setProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [historyPatientId, setHistoryPatientId] = useState("");
  const [uploadedDate, setUploadedDate] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(
    async (filename = "") => {
      if (!accessToken) return;

      setIsLoading(true);

      try {
        const params = new URLSearchParams({ limit: "50" });

        if (filename) {
          params.set("filename", filename);
        }

        if (historyPatientId) {
          params.set("patient_id", historyPatientId);
        }

        if (uploadedDate) {
          params.set("uploaded_from", `${uploadedDate}T00:00:00`);
          params.set("uploaded_to", `${uploadedDate}T23:59:59`);
        }

        const [patientResult, documentResult] = await Promise.all([
          getPatients(accessToken),
          getDocuments(accessToken, `?${params.toString()}`),
        ]);

        setPatients(patientResult.items);
        setDocuments(documentResult.items);
      } catch (caught) {
        setError(
          caught instanceof Error
            ? caught.message
            : "Could not load document information",
        );
      } finally {
        setIsLoading(false);
      }
    },
    [accessToken, historyPatientId, uploadedDate],
  );

  useEffect(() => {
    void load();
  }, [load]);

  function chooseFile(candidate: File | undefined) {
    setError(null);
    setNotice(null);

    if (!candidate) return;

    if (!isSupportedFile(candidate)) {
      setError("Choose a PDF, DOCX, PNG, JPG, or JPEG file.");
      return;
    }

    if (candidate.size > maxFileSize) {
      setError("Files must be 20 MB or smaller.");
      return;
    }

    setFile(candidate);
  }

  function drop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    chooseFile(event.dataTransfer.files.item(0) ?? undefined);
  }

  function change(event: ChangeEvent<HTMLInputElement>) {
    chooseFile(event.target.files?.[0]);
  }

  async function submit() {
    if (!file || !patientId || !accessToken) {
      setError("Select both a patient and a document.");
      return;
    }

    setIsUploading(true);
    setProgress(0);
    setError(null);
    setNotice(null);

    try {
      const document = await uploadDocument(
        accessToken,
        Number(patientId),
        file,
        setProgress,
      );

      setDocuments((current) => [document, ...current]);
      setNotice(
        `${file.name} uploaded and text extraction started.`,
      );
      setFile(null);
      setProgress(100);
    } catch (caught) {
      setError(
        caught instanceof Error ? caught.message : "Upload failed",
      );
    } finally {
      setIsUploading(false);
    }
  }

  async function remove(document: DocumentRecord) {
    if (
      !accessToken ||
      !window.confirm(`Delete ${document.original_filename}?`)
    ) {
      return;
    }

    try {
      await deleteDocument(accessToken, document.id);

      setDocuments((current) =>
        current.filter((item) => item.id !== document.id),
      );

      setNotice("Document deleted.");
    } catch (caught) {
      setError(
        caught instanceof Error ? caught.message : "Delete failed",
      );
    }
  }

  return (
    <div>
      <header className="mb-8">
        <h1 className="text-2xl font-semibold tracking-tight">
          Document upload
        </h1>

        <p className="mt-2 text-slate-600">
          {canUpload
            ? "Securely add patient documents and prepare clean text for later clinical review."
            : "View patient documents and access the clinical review workflow."}
        </p>
      </header>

      {notice && (
        <div
          role="status"
          className="mb-5 rounded-md border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800"
        >
          {notice}
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="mb-5 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700"
        >
          {error}
        </div>
      )}

      {/* Upload section - Provider/Admin only */}
      {canUpload && (
        <section className="rounded-xl border bg-white p-6 shadow-sm">
          <div
            onDragOver={(event) => event.preventDefault()}
            onDrop={drop}
            className="rounded-lg border-2 border-dashed border-blue-200 bg-blue-50/40 p-8 text-center"
          >
            <UploadCloud className="mx-auto size-10 text-blue-600" />

            <h2 className="mt-3 font-semibold">
              Upload a patient document
            </h2>

            <p className="mt-1 text-sm text-slate-600">
              PDF, DOCX, PNG, JPG, or JPEG; maximum 20 MB
            </p>

            <label className="mt-5 inline-flex cursor-pointer rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700">
              Browse files

              <input
                onChange={change}
                accept=".pdf,.docx,.png,.jpg,.jpeg"
                type="file"
                className="sr-only"
              />
            </label>
          </div>

          <div className="mt-5 grid gap-4 md:grid-cols-[1fr_2fr_auto] md:items-end">
            <label className="text-sm font-medium">
              Patient

              <select
                value={patientId}
                onChange={(event) => setPatientId(event.target.value)}
                className="mt-1 w-full rounded-md border bg-white px-3 py-2"
                required
              >
                <option value="">Select patient</option>

                {patients.map((patient) => (
                  <option key={patient.id} value={patient.id}>
                    {patient.last_name}, {patient.first_name} —{" "}
                    {patient.mrn}
                  </option>
                ))}
              </select>
            </label>

            <div className="rounded-md border px-3 py-2 text-sm text-slate-600">
              {file ? (
                <span className="flex items-center gap-2">
                  <FileIcon mimeType={file.type} />
                  {file.name}
                  <span className="text-slate-400">
                    {formatBytes(file.size)}
                  </span>
                </span>
              ) : (
                "No document selected"
              )}
            </div>

            <Button
              onClick={() => void submit()}
              disabled={!file || !patientId || isUploading}
            >
              {isUploading ? "Uploading..." : "Upload"}
            </Button>
          </div>

          {isUploading && (
            <div className="mt-4">
              <div className="mb-1 flex justify-between text-xs text-slate-600">
                <span>Uploading and extracting</span>
                <span>{progress}%</span>
              </div>

              <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full bg-blue-600 transition-all"
                  style={{ width: `${progress}%` }}
                />
              </div>
            </div>
          )}
        </section>
      )}

      {/* Document history - Everyone with access can view */}
      <section className="mt-8 rounded-xl border bg-white shadow-sm">
        <div className="flex flex-col gap-3 border-b p-5">
          <div>
            <h2 className="font-semibold">Upload history</h2>

            <p className="text-sm text-slate-600">
              Search by patient, filename, or upload date.
            </p>
          </div>

          <form
            onSubmit={(event) => {
              event.preventDefault();
              void load(search);
            }}
            className="grid gap-2 sm:grid-cols-4"
          >
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search filename"
              className="rounded-md border px-3 py-2 text-sm"
            />

            <select
              value={historyPatientId}
              onChange={(event) =>
                setHistoryPatientId(event.target.value)
              }
              className="rounded-md border bg-white px-3 py-2 text-sm"
            >
              <option value="">All patients</option>

              {patients.map((patient) => (
                <option key={patient.id} value={patient.id}>
                  {patient.last_name}, {patient.first_name}
                </option>
              ))}
            </select>

            <input
              type="date"
              value={uploadedDate}
              onChange={(event) =>
                setUploadedDate(event.target.value)
              }
              className="rounded-md border px-3 py-2 text-sm"
            />

            <Button type="submit" variant="outline" size="sm">
              <Search size={16} />
              Search
            </Button>
          </form>
        </div>

        {isLoading ? (
          <div className="grid min-h-40 place-items-center text-slate-500">
            <LoaderCircle className="mr-2 animate-spin" />
            Loading documents...
          </div>
        ) : documents.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-500">
            No documents found.
          </p>
        ) : (
          <ul className="divide-y">
            {documents.map((document) => (
              <li
                key={document.id}
                className="flex items-center gap-3 p-4"
              >
                <FileIcon mimeType={document.mime_type} />

                <div className="min-w-0 flex-1">
                  <Link
                    to={`/documents/${document.id}`}
                    className="font-medium text-slate-900 hover:text-blue-700"
                  >
                    {document.original_filename}
                  </Link>

                  <p className="truncate text-sm text-slate-500">
                    {document.patient.first_name}{" "}
                    {document.patient.last_name} —{" "}
                    {formatBytes(document.size)} —{" "}
                    {new Date(
                      document.uploaded_at,
                    ).toLocaleString()}
                  </p>
                </div>

                <span
                  className={`rounded-full px-2 py-1 text-xs font-medium ${
                    document.status === "extracted"
                      ? "bg-emerald-50 text-emerald-700"
                      : document.status === "failed"
                        ? "bg-red-50 text-red-700"
                        : "bg-amber-50 text-amber-700"
                  }`}
                >
                  {document.status}
                </span>

                {/* Delete - Provider/Admin only */}
                {canUpload && (
                  <button
                    onClick={() => void remove(document)}
                    className="rounded p-2 text-slate-500 hover:bg-red-50 hover:text-red-700"
                    aria-label={`Delete ${document.original_filename}`}
                  >
                    <Trash2 size={17} />
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}