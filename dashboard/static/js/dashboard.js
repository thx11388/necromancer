
"use strict";

const ALLOWED_EXTENSIONS = new Set([".cbl", ".cob", ".cpy"]);
const MAX_UPLOAD_SIZE = 1024 * 1024;

const form = document.querySelector("#upload-form");
const fileInput = document.querySelector("#source-file");
const dropzone = document.querySelector("#upload-dropzone");
const selectedFile = document.querySelector("#selected-file");
const uploadButton = document.querySelector("#upload-button");
const uploadMessage = document.querySelector("#upload-message");
const uploadList = document.querySelector("#upload-list");
const uploadCount = document.querySelector("#upload-count");
const refreshButton = document.querySelector("#refresh-uploads");

if (
    !form || !fileInput || !dropzone || !selectedFile ||
    !uploadButton || !uploadMessage || !uploadList ||
    !uploadCount || !refreshButton
) {
    console.error("Upload interface elements are missing.");
} else {
    function setMessage(message, type = "") {
        uploadMessage.textContent = message;
        uploadMessage.className = "upload-message";

        if (type) {
            uploadMessage.classList.add(type);
        }
    }

    function validateFile(file) {
        if (!file) {
            return "Please select a file.";
        }

        const extension = file.name.includes(".")
            ? `.${file.name.split(".").pop().toLowerCase()}`
            : "";

        if (!ALLOWED_EXTENSIONS.has(extension)) {
            return "Unsupported file type. Use .cbl, .cob or .cpy.";
        }

        if (file.size === 0) {
            return "Empty files are not allowed.";
        }

        if (file.size > MAX_UPLOAD_SIZE) {
            return "File exceeds the 1 MB size limit.";
        }

        return "";
    }

    function handleFileSelection(file) {
        if (!file) {
            selectedFile.textContent = "No file selected";
            uploadButton.disabled = true;
            setMessage("");
            return;
        }

        const error = validateFile(file);

        selectedFile.textContent = file.name;
        uploadButton.disabled = Boolean(error);
        setMessage(error, error ? "error" : "");
    }

    fileInput.addEventListener("change", () => {
        handleFileSelection(fileInput.files[0]);
    });

    dropzone.addEventListener("dragover", (event) => {
        event.preventDefault();
        dropzone.classList.add("dragover");
    });

    dropzone.addEventListener("dragleave", (event) => {
        if (!dropzone.contains(event.relatedTarget)) {
            dropzone.classList.remove("dragover");
        }
    });

    dropzone.addEventListener("drop", (event) => {
        event.preventDefault();
        dropzone.classList.remove("dragover");

        const file = event.dataTransfer.files[0];

        if (!file) {
            return;
        }

        const transfer = new DataTransfer();
        transfer.items.add(file);
        fileInput.files = transfer.files;

        handleFileSelection(file);
    });

    function formatFileSize(bytes) {
        if (bytes < 1024) {
            return `${bytes} B`;
        }

        return `${(bytes / 1024).toFixed(1)} KB`;
    }

    function createHistoryItem(upload) {
        const item = document.createElement("article");
        item.className = "upload-item";

        const info = document.createElement("div");
        info.className = "upload-file-info";

        const name = document.createElement("strong");
        name.textContent = upload.original_filename;

        const metadata = document.createElement("span");
        metadata.className = "upload-file-meta";

        const date = new Date(upload.uploaded_at);
        const formattedDate = Number.isNaN(date.getTime())
            ? "Unknown date"
            : new Intl.DateTimeFormat(undefined, {
                dateStyle: "medium",
                timeStyle: "short",
            }).format(date);

        metadata.textContent =
            `${upload.extension.toUpperCase()} · ` +
            `${formatFileSize(upload.size)} · ${formattedDate}`;

        const status = document.createElement("span");
        status.className = "upload-status";
        status.textContent = upload.status.toUpperCase();

        info.append(name, metadata);
        item.append(info, status);

        return item;
    }

    async function loadUploads() {
        uploadList.replaceChildren();

        const loading = document.createElement("p");
        loading.className = "empty-state";
        loading.textContent = "Loading uploaded files...";
        uploadList.append(loading);

        try {
            const response = await fetch("/api/uploads");

            if (!response.ok) {
                throw new Error("Unable to retrieve upload history.");
            }

            const data = await response.json();
            const uploads = data.uploads;

            uploadList.replaceChildren();
            uploadCount.textContent = `${data.count} uploaded`;

            if (!Array.isArray(uploads) || uploads.length === 0) {
                const empty = document.createElement("p");
                empty.className = "empty-state";
                empty.textContent = "No source files uploaded yet.";
                uploadList.append(empty);
                return;
            }

            for (const upload of uploads) {
                uploadList.append(createHistoryItem(upload));
            }
        } catch (error) {
            uploadList.replaceChildren();

            const message = document.createElement("p");
            message.className = "empty-state";
            message.textContent = error.message;
            uploadList.append(message);
        }
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        const file = fileInput.files[0];
        const validationError = validateFile(file);

        if (validationError) {
            setMessage(validationError, "error");
            return;
        }

        uploadButton.disabled = true;
        uploadButton.textContent = "Uploading...";
        setMessage("Uploading source file...");

        try {
            const formData = new FormData();
            formData.append("file", file);

            const response = await fetch("/api/uploads", {
                method: "POST",
                body: formData,
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    result.detail || "Upload failed."
                );
            }

            setMessage(
                "Source uploaded successfully. No compilation or execution performed.",
                "success"
            );


            form.reset();
            selectedFile.textContent = "No file selected";
            uploadButton.disabled = true;

            await loadUploads();

        } catch (error) {
            setMessage(error.message, "error");
        } finally {
            uploadButton.textContent = "Upload Source";
            uploadButton.disabled = !fileInput.files[0] ||
                Boolean(validateFile(fileInput.files[0]));
        }
    });

    refreshButton.addEventListener("click", loadUploads);

    loadUploads();
}

console.info("Necromancer dashboard loaded.");
