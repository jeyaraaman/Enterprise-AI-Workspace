"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  FileText,
  Trash2,
  Search,
  RefreshCw,
  Loader2,
  File,
  Upload,
  FileUp,
  X,
  CheckCircle2,
  AlertCircle,
  Database,
  Sparkles,
  Files,
  ShieldCheck,
} from "lucide-react";

import api, {
  Document,
  DocumentSearchResult,
} from "@/lib/api";

const MAX_FILE_SIZE = 20 * 1024 * 1024;
const ACCEPTED_FILES = ".pdf,.docx,.txt";

type DocumentFilter = "all" | "pdf" | "docx" | "txt";

export default function DocumentsPage() {
  const router = useRouter();

  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [searchQuery, setSearchQuery] = useState("");
  const [searching, setSearching] = useState(false);
  const [searchResults, setSearchResults] = useState<DocumentSearchResult[]>([]);

  const [deletingId, setDeletingId] = useState<number | null>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");
  const [uploadError, setUploadError] = useState("");

  const [documentFilter, setDocumentFilter] = useState<DocumentFilter>("all");

  const fileInputRef = useRef<HTMLInputElement>(null);

  const loadDocuments = useCallback(async (showLoader = true) => {
    const token = localStorage.getItem("access_token");

    if (!token) {
      router.push("/login");
      return;
    }

    try {
      if (showLoader) setLoading(true);
      setError("");

      const data = await api.getDocuments(token);
      setDocuments(data);
    } catch (err: unknown) {
      const message =
        err instanceof Error ? err.message : "Failed to load documents.";

      console.error(err);

      if (
        message.toLowerCase().includes("authentication") ||
        message.toLowerCase().includes("token")
      ) {
        localStorage.removeItem("access_token");
        router.push("/login");
        return;
      }

      setError(message);
    } finally {
      if (showLoader) setLoading(false);
    }
  }, [router]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void loadDocuments();
  }, [loadDocuments]);

  function validateFile(file: File): string {
    if (!/\.(pdf|docx|txt)$/i.test(file.name)) {
      return "Unsupported file type. Please select a PDF, DOCX, or TXT file.";
    }

    if (file.size === 0) {
      return "The selected file is empty.";
    }

    if (file.size > MAX_FILE_SIZE) {
      return "The maximum file size is 20 MB.";
    }

    return "";
  }

  function handleFileSelection(file?: File) {
    setUploadMessage("");
    setUploadError("");

    if (!file) {
      setSelectedFile(null);
      return;
    }

    const validationError = validateFile(file);

    if (validationError) {
      setSelectedFile(null);
      setUploadError(validationError);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }

      return;
    }

    setSelectedFile(file);
  }

  async function handleUpload(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!selectedFile || uploading) return;

    const token = localStorage.getItem("access_token");

    if (!token) {
      router.push("/login");
      return;
    }

    const validationError = validateFile(selectedFile);

    if (validationError) {
      setUploadError(validationError);
      return;
    }

    try {
      setUploading(true);
      setUploadError("");
      setUploadMessage("");

      await api.uploadDocument(selectedFile, token);

      setUploadMessage(
        `"${selectedFile.name}" was uploaded and processed successfully.`
      );

      setSelectedFile(null);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }

      setSearchResults([]);
      await loadDocuments(false);
    } catch (err: unknown) {
      setUploadError(
        err instanceof Error
          ? err.message
          : "Document upload failed. Please try again."
      );
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(documentId: number) {
    const token = localStorage.getItem("access_token");

    if (!token) {
      router.push("/login");
      return;
    }

    const confirmed = window.confirm(
      "Are you sure you want to delete this document?"
    );

    if (!confirmed) return;

    try {
      setDeletingId(documentId);

      await api.deleteDocument(documentId, token);

      setDocuments((current) =>
        current.filter((document) => document.id !== documentId)
      );

      setSearchResults((current) =>
        current.filter((result) => result.document_id !== documentId)
      );
    } catch (err: unknown) {
      alert(
        err instanceof Error ? err.message : "Failed to delete document."
      );
    } finally {
      setDeletingId(null);
    }
  }

  async function handleSearch(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const query = searchQuery.trim();

    if (!query) {
      setSearchResults([]);
      return;
    }

    const token = localStorage.getItem("access_token");

    if (!token) {
      router.push("/login");
      return;
    }

    try {
      setSearching(true);
      setError("");

      const response = await api.searchDocuments(query, token, 10);
      setSearchResults(response.results);

      if (response.results.length === 0) {
        setError("No relevant document chunks were found.");
      }
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : "Document search failed."
      );
    } finally {
      setSearching(false);
    }
  }

  function formatFileSize(size: number): string {
    if (!size) return "Unknown size";
    if (size < 1024) return `${size} B`;

    if (size < 1024 * 1024) {
      return `${(size / 1024).toFixed(1)} KB`;
    }

    return `${(size / (1024 * 1024)).toFixed(1)} MB`;
  }

  function formatDate(date: string): string {
    try {
      return new Date(date).toLocaleString();
    } catch {
      return date;
    }
  }

  function getFileIcon(fileType: string) {
    if (fileType?.includes("pdf")) {
      return <FileText className="h-5 w-5" />;
    }

    return <File className="h-5 w-5" />;
  }

  function getExtension(document: Document): DocumentFilter {
    const filename = (
      document.original_filename || document.filename
    ).toLowerCase();

    if (filename.endsWith(".pdf")) return "pdf";
    if (filename.endsWith(".docx")) return "docx";
    if (filename.endsWith(".txt")) return "txt";

    return "all";
  }

  const filteredDocuments = documents.filter((document) => {
    if (documentFilter === "all") return true;
    return getExtension(document) === documentFilter;
  });

  const filterOptions: {
    value: DocumentFilter;
    label: string;
  }[] = [
    { value: "all", label: "All files" },
    { value: "pdf", label: "PDF" },
    { value: "docx", label: "DOCX" },
    { value: "txt", label: "TXT" },
  ];

  return (
    <main className="min-h-screen bg-[#111113] text-zinc-100">
      {/* Header */}
      <header className="sticky top-0 z-20 border-b border-white/[0.07] bg-[#111113]/95 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-4">
            <Link
              href="/"
              className="rounded-xl border border-white/[0.08] p-2.5 text-zinc-400 transition hover:bg-white/[0.05] hover:text-white"
              aria-label="Back to workspace"
            >
              <ArrowLeft className="h-5 w-5" />
            </Link>

            <div>
              <div className="flex items-center gap-2">
                <Database className="h-5 w-5 text-violet-400" />
                <h1 className="text-lg font-semibold tracking-tight sm:text-xl">
                  Knowledge Base
                </h1>
              </div>

              <p className="mt-1 text-xs text-zinc-500 sm:text-sm">
                Manage your enterprise knowledge and documents
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => void loadDocuments()}
            disabled={loading}
            className="flex items-center gap-2 rounded-xl border border-white/[0.1] bg-white/[0.03] px-3 py-2.5 text-xs font-medium text-zinc-300 transition hover:border-violet-400/30 hover:bg-white/[0.06] disabled:opacity-50 sm:px-4 sm:text-sm"
          >
            <RefreshCw
              className={`h-4 w-4 ${loading ? "animate-spin" : ""}`}
            />
            <span className="hidden sm:inline">Refresh</span>
          </button>
        </div>
      </header>

      <div className="mx-auto max-w-7xl px-4 py-7 sm:px-6 lg:px-8">
        {/* Introduction */}
        <section className="mb-7">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-violet-300">
            <Sparkles className="h-4 w-4" />
            Enterprise intelligence
          </div>

          <h2 className="mt-3 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
            Your knowledge, powered by AI.
          </h2>

          <p className="mt-2 max-w-2xl text-sm leading-6 text-zinc-500">
            Upload your company documents, build your knowledge base
            and find relevant information using semantic search.
          </p>
        </section>

        {/* Overview cards */}
        <section className="mb-7 grid gap-4 sm:grid-cols-2">
          <div className="rounded-2xl border border-white/[0.08] bg-[#1b1b1e] p-5">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs font-medium text-zinc-500">
                  Total documents
                </p>
                <p className="mt-2 text-3xl font-semibold text-white">
                  {documents.length}
                </p>
              </div>

              <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-violet-400/15 bg-violet-500/10">
                <Files className="h-5 w-5 text-violet-300" />
              </div>
            </div>

            <p className="mt-3 text-xs text-zinc-500">
              Documents in your workspace
            </p>
          </div>

          <div className="rounded-2xl border border-white/[0.08] bg-[#1b1b1e] p-5">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs font-medium text-zinc-500">
                  Knowledge search
                </p>
                <p className="mt-2 text-lg font-semibold text-white">
                  Semantic retrieval
                </p>
              </div>

              <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-emerald-400/15 bg-emerald-500/10">
                <ShieldCheck className="h-5 w-5 text-emerald-300" />
              </div>
            </div>

            <p className="mt-3 text-xs text-zinc-500">
              Find information based on document meaning
            </p>
          </div>
        </section>

        {/* Upload documents */}
        <section className="mb-6 rounded-2xl border border-white/[0.08] bg-[#1b1b1e]/90 p-5 shadow-xl shadow-black/10 sm:p-6">
          <div className="mb-5 flex items-start gap-3">
            <div className="rounded-xl border border-violet-400/15 bg-violet-500/10 p-3 text-violet-300">
              <FileUp className="h-6 w-6" />
            </div>

            <div>
              <h2 className="text-base font-semibold text-white sm:text-lg">
                Upload Documents
              </h2>
              <p className="mt-1 text-sm text-zinc-400">
                Add documents to your company knowledge base.
              </p>
              <p className="mt-2 text-xs text-zinc-500">
                PDF, DOCX or TXT · Maximum file size: 20 MB
              </p>
            </div>
          </div>

          <form onSubmit={handleUpload} className="space-y-4">
            <label
              htmlFor="document-upload"
              className="group flex min-h-40 cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-white/[0.12] bg-[#151518] px-4 py-8 text-center transition hover:border-violet-400/50 hover:bg-violet-500/[0.06]"
            >
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl border border-violet-400/15 bg-violet-500/10">
                <Upload className="h-6 w-6 text-violet-300 transition group-hover:-translate-y-1" />
              </div>

              <span className="text-sm font-semibold text-zinc-200">
                Click to choose a document
              </span>

              <span className="mt-2 text-xs text-zinc-500">
                Select a PDF, Word document or text file
              </span>

              <input
                ref={fileInputRef}
                id="document-upload"
                type="file"
                accept={ACCEPTED_FILES}
                disabled={uploading}
                onChange={(event) =>
                  handleFileSelection(event.target.files?.[0])
                }
                className="sr-only"
              />
            </label>

            {selectedFile && (
              <div className="flex items-center justify-between gap-3 rounded-xl border border-violet-400/20 bg-violet-500/[0.05] p-4">
                <div className="flex min-w-0 items-center gap-3">
                  <div className="rounded-lg bg-violet-500/10 p-2 text-violet-300">
                    {getFileIcon(
                      selectedFile.name.toLowerCase().endsWith(".pdf")
                        ? "application/pdf"
                        : selectedFile.name.toLowerCase().endsWith(".docx")
                          ? "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                          : "text/plain"
                    )}
                  </div>

                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-zinc-200">
                      {selectedFile.name}
                    </p>
                    <p className="mt-1 text-xs text-zinc-500">
                      {formatFileSize(selectedFile.size)}
                    </p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => handleFileSelection(undefined)}
                  disabled={uploading}
                  aria-label="Remove selected file"
                  className="rounded-lg p-2 text-zinc-500 transition hover:bg-white/[0.06] hover:text-white disabled:opacity-50"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            )}

            {uploadError && (
              <div
                role="alert"
                className="flex items-start gap-2 rounded-xl border border-red-500/20 bg-red-500/[0.07] p-3 text-sm text-red-300"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{uploadError}</span>
              </div>
            )}

            {uploadMessage && (
              <div
                role="status"
                className="flex items-start gap-2 rounded-xl border border-emerald-500/20 bg-emerald-500/[0.07] p-3 text-sm text-emerald-300"
              >
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{uploadMessage}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={!selectedFile || uploading}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-violet-950/30 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40 sm:w-auto"
            >
              {uploading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Processing document...
                </>
              ) : (
                <>
                  <Upload className="h-4 w-4" />
                  Upload and Process
                </>
              )}
            </button>

            {uploading && (
              <p className="text-xs text-zinc-500">
                Extracting text and generating embeddings. Large
                documents may take a little time to process.
              </p>
            )}
          </form>
        </section>

        {/* Semantic search */}
        <section className="mb-8 rounded-2xl border border-white/[0.08] bg-[#1b1b1e]/90 p-5 shadow-xl shadow-black/10 sm:p-6">
          <div className="mb-5 flex items-start gap-3">
            <div className="rounded-xl border border-violet-400/15 bg-violet-500/10 p-3">
              <Search className="h-5 w-5 text-violet-300" />
            </div>

            <div>
              <h2 className="text-base font-semibold text-white sm:text-lg">
                Search Knowledge Base
              </h2>
              <p className="mt-1 text-sm text-zinc-500">
                Find relevant information across your uploaded documents.
              </p>
            </div>
          </div>

          <form
            onSubmit={handleSearch}
            className="flex flex-col gap-3 sm:flex-row"
          >
            <div className="relative flex-1">
              <Search className="absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-zinc-500" />

              <input
                type="text"
                value={searchQuery}
                onChange={(event) => setSearchQuery(event.target.value)}
                placeholder="Ask something about your documents..."
                className="w-full rounded-xl border border-white/[0.1] bg-[#151518] py-3.5 pl-12 pr-4 text-sm text-white outline-none transition placeholder:text-zinc-600 focus:border-violet-400/50 focus:ring-2 focus:ring-violet-500/10"
              />
            </div>

            <button
              type="submit"
              disabled={searching || !searchQuery.trim()}
              className="flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 px-6 py-3 text-sm font-semibold text-white transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {searching ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Searching...
                </>
              ) : (
                <>
                  <Search className="h-4 w-4" />
                  Search
                </>
              )}
            </button>
          </form>
        </section>

        {/* General error */}
        {error && (
          <div
            role="alert"
            className="mb-6 flex items-start gap-3 rounded-xl border border-red-500/20 bg-red-500/[0.07] p-4 text-sm text-red-300"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            {error}
          </div>
        )}

        {/* Search results */}
        {searchResults.length > 0 && (
          <section className="mb-8">
            <div className="mb-4">
              <h2 className="text-lg font-semibold text-white">
                Search Results
              </h2>
              <p className="mt-1 text-sm text-zinc-500">
                {searchResults.length} relevant chunks found
              </p>
            </div>

            <div className="space-y-3">
              {searchResults.map((result, index) => (
                <div
                  key={`${result.chunk_id}-${index}`}
                  className="rounded-2xl border border-white/[0.08] bg-[#1b1b1e] p-5 transition hover:border-violet-400/20"
                >
                  <div className="mb-3 flex items-start justify-between gap-4">
                    <div className="flex min-w-0 items-center gap-3">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-violet-500/10 text-violet-300">
                        <FileText className="h-5 w-5" />
                      </div>

                      <div className="min-w-0">
                        <h3 className="truncate text-sm font-semibold text-zinc-200">
                          {result.document_name}
                        </h3>
                        <p className="mt-1 text-xs text-zinc-500">
                          Chunk {result.chunk_id}
                        </p>
                      </div>
                    </div>

                    <span className="shrink-0 rounded-full border border-violet-400/15 bg-violet-500/10 px-3 py-1 text-xs font-semibold text-violet-300">
                      {(result.similarity * 100).toFixed(1)}% match
                    </span>
                  </div>

                  <div className="rounded-xl bg-[#151518] p-4">
                    <p className="whitespace-pre-wrap text-sm leading-7 text-zinc-400">
                      {result.content}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Document list */}
        <section>
          <div className="mb-5 space-y-4">
            <div>
              <h2 className="text-lg font-semibold text-white">
                Your Documents
              </h2>
              <p className="mt-1 text-sm text-zinc-500">
                Showing {filteredDocuments.length} of {documents.length} documents
              </p>
            </div>

            {/* Filters */}
            <div className="flex flex-wrap items-center gap-2">
              {filterOptions.map((filter) => (
                <button
                  key={filter.value}
                  type="button"
                  onClick={() => setDocumentFilter(filter.value)}
                  aria-pressed={documentFilter === filter.value}
                  className={`rounded-xl border px-4 py-2 text-xs font-semibold transition ${
                    documentFilter === filter.value
                      ? "border-violet-400/30 bg-violet-500/15 text-violet-300"
                      : "border-white/[0.08] bg-[#1b1b1e] text-zinc-400 hover:border-violet-400/20 hover:text-white"
                  }`}
                >
                  {filter.label}
                  <span className="ml-2 opacity-70">
                    {filter.value === "all"
                      ? documents.length
                      : documents.filter(
                          (document) =>
                            getExtension(document) === filter.value
                        ).length}
                  </span>
                </button>
              ))}
            </div>
          </div>

          {loading ? (
            <div className="flex items-center justify-center rounded-2xl border border-white/[0.08] bg-[#1b1b1e] py-20">
              <div className="flex items-center gap-3 text-sm text-zinc-500">
                <Loader2 className="h-5 w-5 animate-spin text-violet-400" />
                Loading documents...
              </div>
            </div>
          ) : documents.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-white/[0.12] bg-[#1b1b1e] py-20 text-center">
              <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-violet-500/10">
                <FileText className="h-7 w-7 text-violet-300" />
              </div>
              <h3 className="font-semibold text-zinc-200">
                No documents yet
              </h3>
              <p className="mt-2 text-sm text-zinc-500">
                Upload documents to build your company knowledge base.
              </p>
            </div>
          ) : filteredDocuments.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-white/[0.12] bg-[#1b1b1e] py-16 text-center">
              <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-violet-500/10">
                <Search className="h-6 w-6 text-violet-300" />
              </div>
              <h3 className="font-semibold text-zinc-200">
                No {documentFilter.toUpperCase()} documents found
              </h3>
              <p className="mt-2 text-sm text-zinc-500">
                Try another file filter to see your documents.
              </p>
              <button
                type="button"
                onClick={() => setDocumentFilter("all")}
                className="mt-5 rounded-xl border border-violet-400/20 bg-violet-500/10 px-4 py-2 text-xs font-semibold text-violet-300 transition hover:bg-violet-500/20"
              >
                Show all documents
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
              {filteredDocuments.map((document) => {
                const extension = getExtension(document);

                return (
                  <div
                    key={document.id}
                    className="group min-w-0 rounded-xl border border-white/[0.08] bg-[#1b1b1e] p-3.5 transition hover:-translate-y-0.5 hover:border-violet-400/25 hover:shadow-lg hover:shadow-black/10"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-violet-400/15 bg-violet-500/10 text-violet-300">
                        {getFileIcon(document.file_type)}
                      </div>

                      <button
                        type="button"
                        onClick={() => void handleDelete(document.id)}
                        disabled={deletingId === document.id}
                        className="rounded-lg p-1.5 text-zinc-500 transition hover:bg-red-500/10 hover:text-red-400 disabled:opacity-50"
                        title="Delete document"
                        aria-label={`Delete ${document.original_filename || document.filename}`}
                      >
                        {deletingId === document.id ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <Trash2 className="h-4 w-4" />
                        )}
                      </button>
                    </div>

                    <div className="mt-3">
                      <div className="flex items-start justify-between gap-2">
                        <h3
                          className="min-w-0 truncate text-xs font-semibold text-zinc-200 sm:text-sm"
                          title={document.original_filename || document.filename}
                        >
                          {document.original_filename || document.filename}
                        </h3>

                        <span className="shrink-0 rounded-md border border-violet-400/15 bg-violet-500/10 px-1.5 py-0.5 text-[9px] font-bold uppercase text-violet-300">
                          {extension === "all" ? "FILE" : extension}
                        </span>
                      </div>

                      <p className="mt-1.5 truncate text-[10px] text-zinc-500 sm:text-xs">
                        {document.file_type || "Unknown type"}
                      </p>

                      <div className="mt-3 space-y-1.5 border-t border-white/[0.06] pt-3 text-[10px] text-zinc-500 sm:text-xs">
                        <div className="flex items-center justify-between gap-2">
                          <span>Size</span>
                          <span className="text-zinc-300">
                            {formatFileSize(document.file_size)}
                          </span>
                        </div>

                        <div className="flex items-center justify-between gap-2">
                          <span>Added</span>
                          <span className="truncate text-right text-zinc-300">
                            {formatDate(document.created_at)}
                          </span>
                        </div>

                        {document.status && (
                          <div className="flex items-center justify-between gap-2">
                            <span>Status</span>
                            <span
                              className={`rounded-full border px-2 py-0.5 font-medium ${
                                document.status.toLowerCase() === "processed"
                                  ? "border-emerald-500/15 bg-emerald-500/10 text-emerald-300"
                                  : document.status.toLowerCase() === "failed"
                                    ? "border-red-500/15 bg-red-500/10 text-red-300"
                                    : "border-amber-500/15 bg-amber-500/10 text-amber-300"
                              }`}
                            >
                              {document.status}
                            </span>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>

        <footer className="mt-12 border-t border-white/[0.06] py-5 text-center">
          <p className="text-xs text-zinc-600">
            Enterprise AI Workspace · Secure document knowledge management
          </p>
        </footer>
      </div>
    </main>
  );
}