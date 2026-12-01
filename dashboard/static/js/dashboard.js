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

const analysisStatus = document.querySelector("#analysis-status");
const analysisMessage = document.querySelector("#analysis-message");
const analysisResults = document.querySelector("#analysis-results");

const generationForm = document.querySelector("#generation-form");
const toolNameInput = document.querySelector("#tool-name");
const toolDescriptionInput = document.querySelector("#tool-description");
const generateToolButton = document.querySelector("#generate-tool-button");
const generationStatus = document.querySelector("#generation-status");
const generationResults = document.querySelector("#generation-results");
const generationOutput = document.querySelector("#generation-output");

const agentForm = document.querySelector("#agent-form");
const agentRequest = document.querySelector("#agent-request");
const agentSubmit = document.querySelector("#agent-submit");
const agentConversation = document.querySelector("#agent-conversation");
const agentStatus = document.querySelector("#agent-status");
const agentResult = document.querySelector("#agent-result");
const agentOutput = document.querySelector("#agent-output");

let currentAnalyzedUploadId = null;

function element(tag, className, text) {
    const node = document.createElement(tag);

    if (className) node.className = className;
    if (text !== undefined && text !== null) {
        node.textContent = String(text);
    }

    return node;
}

function safeArray(value) {
    return Array.isArray(value) ? value : [];
}

function displayValue(value) {
    if (value === null || value === undefined || value === "") {
        return "—";
    }

    if (Array.isArray(value)) {
        return value.length ? value.map(displayValue).join(", ") : "—";
    }

    if (typeof value === "object") {
        return JSON.stringify(value);
    }

    return String(value);
}

function setAnalysisState(status, message, isError = false) {
    analysisStatus.textContent = status;
    analysisMessage.textContent = message;
    analysisMessage.classList.toggle("error", isError);
}

function createTable(headers, rows) {
    const wrapper = element("div", "analysis-table-wrapper");
    const table = element("table", "analysis-table");
    const thead = document.createElement("thead");
    const headerRow = document.createElement("tr");

    for (const header of headers) {
        headerRow.append(element("th", "", header));
    }

    thead.append(headerRow);

    const tbody = document.createElement("tbody");

    if (!rows.length) {
        const row = document.createElement("tr");
        const cell = element("td", "empty-state", "No records found.");
        cell.colSpan = headers.length;
        row.append(cell);
        tbody.append(row);
    } else {
        for (const values of rows) {
            const row = document.createElement("tr");

            for (const value of values) {
                row.append(element("td", "", displayValue(value)));
            }

            tbody.append(row);
        }
    }

    table.append(thead, tbody);
    wrapper.append(table);

    return wrapper;
}

function renderOverview(program, analysis) {
    const container = document.querySelector("#analysis-overview");
    container.replaceChildren();

    const metrics = [
        ["PROGRAM", program.name],
        ["COPYBOOKS", safeArray(analysis.copybooks).length],
        ["SYMBOLS", safeArray(analysis.symbols).length],
        ["DATA FLOW", safeArray(analysis.data_flow).length],
        ["DEPENDENCIES", safeArray(analysis.dependencies).length],
        ["CONTROL FLOW", safeArray(analysis.control_flow).length],
    ];

    for (const [label, value] of metrics) {
        const card = element("article", "analysis-metric");
        card.append(
            element("span", "analysis-metric-label", label),
            element("strong", "analysis-metric-value", value)
        );
        container.append(card);
    }

    const copybookNames = element(
        "p",
        "analysis-program-copybooks",
        `Referenced copybooks: ${
            safeArray(program.copybooks).join(", ") || "None"
        }`
    );

    container.append(copybookNames);
}

function renderCopybooks(copybooks) {
    const container = document.querySelector("#analysis-copybooks");
    container.replaceChildren();

    if (!copybooks.length) {
        container.append(element("p", "empty-state", "No copybooks used."));
        return;
    }

    for (const copybook of copybooks) {
        const card = element("article", "analysis-copybook");
        const fields = safeArray(copybook.fields);

        card.append(
            element("h4", "", copybook.name || "Unnamed copybook"),
            element("p", "analysis-muted", `${fields.length} declared fields`)
        );

        card.append(createTable(
            ["Field", "Level", "Type", "Picture", "Digits", "Scale"],
            fields.map(field => [
                field.name,
                field.level,
                field.data_type,
                field.picture,
                field.digits,
                field.scale,
            ])
        ));

        container.append(card);
    }
}

function renderSymbols(symbols) {
    const container = document.querySelector("#analysis-symbols");

    container.replaceChildren(createTable(
        ["Variable", "Level", "Type", "Picture", "Digits", "Scale"],
        symbols.map(symbol => [
            symbol.name,
            symbol.level,
            symbol.data_type,
            symbol.picture,
            symbol.digits,
            symbol.scale,
        ])
    ));
}

function renderDataFlow(statements) {
    const container = document.querySelector("#analysis-data-flow");

    container.replaceChildren(createTable(
        ["Line", "Statement", "Operands", "Reads", "Writes"],
        statements.map(statement => [
            statement.line,
            statement.kind,
            statement.operands,
            statement.reads,
            statement.writes,
        ])
    ));
}

function renderDependencies(dependencies) {
    const container = document.querySelector("#analysis-dependencies");

    container.replaceChildren(createTable(
        ["Source", "Target", "Source Line"],
        dependencies.map(dependency => [
            dependency.source,
            dependency.target,
            dependency.line,
        ])
    ));
}

function renderControlFlow(nodes) {
    const container = document.querySelector("#analysis-control-flow");
    container.replaceChildren();

    if (!nodes.length) {
        container.append(element("p", "empty-state", "No control-flow nodes."));
        return;
    }

    function appendNodes(parent, items, depth = 0) {
        for (const item of items) {
            const node = element("div", "control-flow-node");
            node.style.marginLeft = `${Math.min(depth, 8) * 16}px`;

            const heading = element("div", "control-flow-heading");
            heading.append(
                element("strong", "", item.kind || "Statement"),
                element("span", "analysis-muted", `Line ${displayValue(item.line)}`)
            );

            node.append(heading);

            if (safeArray(item.operands).length) {
                node.append(element(
                    "p",
                    "control-flow-detail",
                    `Operands: ${displayValue(item.operands)}`
                ));
            }

            parent.append(node);

            const thenBranch = safeArray(item.then_branch);
            const elseBranch = safeArray(item.else_branch);

            if (thenBranch.length) {
                node.append(element("span", "branch-label", "THEN"));
                appendNodes(node, thenBranch, depth + 1);
            }

            if (elseBranch.length) {
                node.append(element("span", "branch-label", "ELSE"));
                appendNodes(node, elseBranch, depth + 1);
            }
        }
    }

    appendNodes(container, nodes);
}

function renderAnalysis(payload) {
    const analysis = payload.analysis;
    const program = analysis.program || {};

    currentAnalyzedUploadId = payload.upload?.upload_id || null;

    if (currentAnalyzedUploadId && generationForm) {
        const normalizedName = String(program.name || "program")
            .toLowerCase()
            .replace(/[^a-z0-9_]+/g, "_")
            .replace(/^_+|_+$/g, "") || "program";

        toolNameInput.value = `generated_${normalizedName}`;
        toolDescriptionInput.value =
            `Generated tool for COBOL program ${program.name || "program"}.`;

        toolNameInput.disabled = false;
        toolDescriptionInput.disabled = false;
        generateToolButton.disabled = false;

        generationStatus.textContent =
            `Ready to generate a specification for ${program.name || "program"}.`;

        generationResults.hidden = true;
        generationOutput.textContent = "";
    }

    renderOverview(program, analysis);
    renderCopybooks(safeArray(analysis.copybooks));
    renderSymbols(safeArray(analysis.symbols));
    renderDataFlow(safeArray(analysis.data_flow));
    renderDependencies(safeArray(analysis.dependencies));
    renderControlFlow(safeArray(analysis.control_flow));

    analysisResults.hidden = false;
    setAnalysisState("COMPLETE", `Analysis completed for ${program.name || "program"}.`);
    document.querySelector("#analysis").scrollIntoView({
        behavior: "smooth",
        block: "start",
    });
}

async function analyzeUpload(uploadId, button) {
    currentAnalyzedUploadId = null;

    if (generationForm) {
        toolNameInput.disabled = true;
        toolDescriptionInput.disabled = true;
        generateToolButton.disabled = true;
        generationResults.hidden = true;
        generationStatus.textContent = "Waiting for analysis to complete...";
    }

    button.disabled = true;
    button.textContent = "Analyzing...";

    analysisResults.hidden = true;
    setAnalysisState("RUNNING", "Parsing and analyzing uploaded COBOL source...");

    try {
        const response = await fetch(
            `/api/analysis/${encodeURIComponent(uploadId)}`,
            { method: "POST" }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Analysis failed.");
        }

        renderAnalysis(result);
    } catch (error) {
        setAnalysisState("FAILED", error.message, true);
        analysisResults.hidden = true;
    } finally {
        button.disabled = false;
        button.textContent = "Analyze";
    }
}

if (
    generationForm && toolNameInput && toolDescriptionInput &&
    generateToolButton && generationStatus &&
    generationResults && generationOutput
) {
    generationForm.addEventListener("submit", async event => {
        event.preventDefault();

        if (!currentAnalyzedUploadId) {
            generationStatus.textContent =
                "Analyze a COBOL program before generating a specification.";
            return;
        }

        generateToolButton.disabled = true;
        generateToolButton.textContent = "Generating...";
        generationResults.hidden = true;
        generationStatus.textContent = "Generating MCP tool specification...";

        try {
            const response = await fetch(
                `/api/generation/${encodeURIComponent(currentAnalyzedUploadId)}`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        tool_name: toolNameInput.value.trim(),
                        description: toolDescriptionInput.value.trim(),
                    }),
                }
            );

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.detail || "Tool generation failed.");
            }

            generationOutput.textContent = JSON.stringify(
                result.specification,
                null,
                2
            );

            generationResults.hidden = false;
            generationStatus.textContent =
                "MCP tool specification generated successfully. It has not been registered or executed.";
        } catch (error) {
            generationStatus.textContent = error.message;
            generationStatus.classList.add("error");
        } finally {
            generateToolButton.disabled = !currentAnalyzedUploadId;
            generateToolButton.textContent = "Generate MCP Specification";
        }
    });
}

if (
    agentForm && agentRequest && agentSubmit &&
    agentConversation && agentStatus && agentResult && agentOutput
) {
    agentForm.addEventListener("submit", async event => {
        event.preventDefault();

        const request = agentRequest.value.trim();

        if (!request) {
            agentStatus.textContent = "Enter a request first.";
            agentStatus.classList.add("error");
            return;
        }

        agentSubmit.disabled = true;
        agentSubmit.textContent = "Processing...";
        agentStatus.textContent = "The agent is processing your request...";
        agentStatus.classList.remove("error");
        agentResult.hidden = true;
        agentOutput.textContent = "";

        if (agentConversation.querySelector(".empty-state")) {
            agentConversation.replaceChildren();
        }

        agentConversation.append(
            element("div", "agent-message user", request)
        );

        const loadingMessage = element(
            "div",
            "agent-message assistant",
            "Thinking and invoking the appropriate trusted MCP tool..."
        );
        agentConversation.append(loadingMessage);

        try {
            const response = await fetch("/api/agent", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ request }),
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    result.detail || "The agent request failed."
                );
            }

            loadingMessage.remove();

            const messageClass = result.success
                ? "agent-message assistant"
                : "agent-message assistant error";

            agentConversation.append(
                element(
                    "div",
                    messageClass,
                    result.message || "The agent returned no message."
                )
            );

            if (
                result.tool_result !== null &&
                result.tool_result !== undefined
            ) {
                agentOutput.textContent = JSON.stringify(
                    result.tool_result,
                    null,
                    2
                );
                agentResult.hidden = false;
            }

            agentStatus.textContent = result.success
                ? `Completed${result.tool_name ? ` using ${result.tool_name}.` : "."}`
                : "The request could not be completed.";

            if (!result.success) {
                agentStatus.classList.add("error");
            }
        } catch (error) {
            loadingMessage.remove();

            agentConversation.append(
                element("div", "agent-message assistant error", error.message)
            );

            agentStatus.textContent = error.message;
            agentStatus.classList.add("error");
        } finally {
            agentSubmit.disabled = false;
            agentSubmit.textContent = "Send Request";
        }
    });
}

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

        if (type) uploadMessage.classList.add(type);
    }

    function validateFile(file) {
        if (!file) return "Please select a file.";

        const extension = file.name.includes(".")
            ? `.${file.name.split(".").pop().toLowerCase()}`
            : "";

        if (!ALLOWED_EXTENSIONS.has(extension)) {
            return "Unsupported file type. Use .cbl, .cob or .cpy.";
        }

        if (file.size === 0) return "Empty files are not allowed.";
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

    dropzone.addEventListener("dragover", event => {
        event.preventDefault();
        dropzone.classList.add("dragover");
    });

    dropzone.addEventListener("dragleave", event => {
        if (!dropzone.contains(event.relatedTarget)) {
            dropzone.classList.remove("dragover");
        }
    });

    dropzone.addEventListener("drop", event => {
        event.preventDefault();
        dropzone.classList.remove("dragover");

        const file = event.dataTransfer.files[0];
        if (!file) return;

        const transfer = new DataTransfer();
        transfer.items.add(file);
        fileInput.files = transfer.files;

        handleFileSelection(file);
    });

    function formatFileSize(bytes) {
        if (bytes < 1024) return `${bytes} B`;
        return `${(bytes / 1024).toFixed(1)} KB`;
    }

    function createHistoryItem(upload) {
        const item = element("article", "upload-item");
        const info = element("div", "upload-file-info");
        const name = element("strong", "", upload.original_filename);
        const metadata = element("span", "upload-file-meta");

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

        const status = element(
            "span",
            "upload-status",
            String(upload.status || "stored").toUpperCase()
        );

        info.append(name, metadata);

        const actions = element("div", "upload-item-actions");

        if ([".cbl", ".cob"].includes(upload.extension.toLowerCase())) {
            const analyzeButton = element("button", "analyze-button", "Analyze");
            analyzeButton.type = "button";

            analyzeButton.addEventListener("click", () => {
                analyzeUpload(upload.upload_id, analyzeButton);
            });

            actions.append(analyzeButton);
        } else {
            actions.append(element("span", "copybook-label", "COPYBOOK"));
        }

        actions.append(status);
        item.append(info, actions);

        return item;
    }

    async function loadUploads() {
        uploadList.replaceChildren(
            element("p", "empty-state", "Loading uploaded files...")
        );

        try {
            const response = await fetch("/api/uploads");

            if (!response.ok) {
                throw new Error("Unable to retrieve upload history.");
            }

            const data = await response.json();
            const uploads = safeArray(data.uploads);

            uploadList.replaceChildren();
            uploadCount.textContent = `${data.count} uploaded`;

            if (!uploads.length) {
                uploadList.append(
                    element("p", "empty-state", "No source files uploaded yet.")
                );
                return;
            }

            for (const upload of uploads) {
                uploadList.append(createHistoryItem(upload));
            }
        } catch (error) {
            uploadList.replaceChildren(
                element("p", "empty-state", error.message)
            );
        }
    }

    form.addEventListener("submit", async event => {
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
                throw new Error(result.detail || "Upload failed.");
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
