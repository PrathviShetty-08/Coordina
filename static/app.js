const $ = (selector) =>
    document.querySelector(selector);

const input = $("#input");
const count = $("#count");
const result = $("#result");
const save = $("#save");
const analyze = $("#analyze");

let latest = null;


/* ============================================================
   SAMPLE EVENT
============================================================ */

const sample = `Rahul will handle registration and send the final list by 10 AM.
Ananya, please get the projector before 2 PM.
Kiran can only come after 3 PM, so don't assign her anything before then.
We need two volunteers for stage management tomorrow morning.
Rahul can also manage certificates, but the certificate files need to be ready by 10 AM.`;


/* ============================================================
   BASIC HELPERS
============================================================ */

function esc(value) {

    return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}


function updateCount() {

    count.textContent =
        `${input.value.length} characters`;
}


function setLoading() {

    result.innerHTML = `
        <div class="loading">

            <div class="loader"></div>

            <span class="empty-label">
                ANALYZING EVENT MESSAGES
            </span>

            <p class="meta">
                Co-ordina is extracting tasks,
                people and deadlines…
            </p>

        </div>
    `;
}


/* ============================================================
   SAMPLE BUTTON
============================================================ */

$("#sample").onclick = () => {

    input.value = sample;

    updateCount();

    input.focus();
};


/* ============================================================
   INPUT COUNTER
============================================================ */

input.oninput = updateCount;


/* ============================================================
   ANALYZE
============================================================ */

analyze.onclick = async () => {

    if (!input.value.trim()) {

        alert(
            "Paste some event messages first."
        );

        return;
    }


    analyze.disabled = true;

    analyze.innerHTML =
        "Organizing…";


    setLoading();


    try {

        const response = await fetch(
            "/api/analyze",
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body: JSON.stringify({
                    message: input.value
                })
            }
        );


        const data = await response.json();


        if (!response.ok) {

            throw new Error(
                data.error ||
                "Analysis failed."
            );
        }


        latest = data.data;


        /*
         * Every AI task starts in human-review mode.
         */

        latest.tasks =
            (latest.tasks || [])
                .map(task => ({
                    ...task,
                    review: "pending"
                }));


        render(data);


        save.classList.remove(
            "hidden"
        );


        save.scrollIntoView({
            behavior: "smooth",
            block: "nearest"
        });


    } catch (error) {

        result.innerHTML = `
            <div class="empty">

                <div class="empty-mark">
                    !
                </div>

                <span class="empty-label">
                    ANALYSIS FAILED
                </span>

                <h2>
                    Something went wrong.
                </h2>

                <p>
                    ${esc(error.message)}
                </p>

            </div>
        `;

    } finally {

        analyze.disabled = false;

        analyze.innerHTML =
            "<span>✦</span> Organize with AI";
    }
};


/* ============================================================
   RENDER DASHBOARD
============================================================ */

function render(response) {

    const data = response.data || {};

    const tasks = data.tasks || [];
    const people = data.people || [];
    const conflicts = data.conflicts || [];
    const notes = data.notes || [];
    const uncertainties =
        data.uncertainties || [];


    const summary =
        data.summary || {
            tasks: tasks.length,
            people: people.length,
            deadlines:
                tasks.filter(
                    t => t.deadline_iso
                ).length,
            conflicts: conflicts.length
        };


    const isLocal =
        response.mode === "local-ai";


    result.innerHTML = `

        <div class="result-head">

            <div>

                <span class="num">
                    AI OUTPUT
                </span>

                <h2>
                    Event command center
                </h2>

                <div class="model-line">
                    ${isLocal
                        ? `Local model · ${esc(response.model || "Ollama")}`
                        : "Fallback extraction · Ollama unavailable"}
                </div>

            </div>

            <span class="badge ${isLocal ? "" : "demo"}">
                ${isLocal
                    ? "● GEMMA · LOCAL"
                    : "DEMO FALLBACK"}
            </span>

        </div>


        <!-- STATS -->

        <div class="stats">

            <div class="stat">
                <b>${summary.tasks}</b>
                <span>TASKS</span>
            </div>

            <div class="stat">
                <b>${summary.people}</b>
                <span>PEOPLE</span>
            </div>

            <div class="stat">
                <b>${summary.deadlines}</b>
                <span>DEADLINES</span>
            </div>

            <div class="stat ${summary.conflicts ? "attention" : ""}">
                <b>${summary.conflicts}</b>
                <span>CONFLICTS</span>
            </div>

        </div>


        <!-- NEEDS ATTENTION -->

        ${renderAttention(
            tasks,
            conflicts
        )}


        <!-- TASK REVIEW -->

        <div class="dashboard-section">

            <div class="review-toolbar">

                <div>
                    <h3>TASK REVIEW</h3>

                    <p>
                        Approve, edit or reject AI suggestions
                        before saving.
                    </p>
                </div>

                ${
                    tasks.length
                        ? `
                            <button
                                class="approve-all"
                                onclick="approveAll()"
                            >
                                ✓ Approve all
                            </button>
                          `
                        : ""
                }

            </div>


            ${
                tasks.length
                    ? tasks.map(
                        (task, index) =>
                            renderTask(
                                task,
                                index
                            )
                    ).join("")
                    : `
                        <div class="meta">
                            No tasks were extracted.
                        </div>
                    `
            }

        </div>


        <!-- CONFLICTS -->

        <div class="dashboard-section">

            <h3>
                CONFLICTS & CHECKS
            </h3>

            ${
                conflicts.length
                    ? conflicts.map(
                        conflict =>
                            renderConflict(
                                conflict
                            )
                    ).join("")
                    : `
                        <div class="meta">
                            ✓ No conflicts detected by
                            the current deterministic rules.
                        </div>
                    `
            }

        </div>


        <!-- TIMELINE -->

        <div class="dashboard-section">

            <h3>
                DEADLINE TIMELINE
            </h3>

            ${renderTimeline(tasks)}

        </div>


        <!-- PEOPLE -->

        <div class="dashboard-section">

            <h3>
                PEOPLE & AVAILABILITY
            </h3>

            ${
                people.length
                    ? `
                        <div class="people-grid">
                            ${people.map(
                                person => `
                                    <div class="person">

                                        <div class="person-name">
                                            ${esc(person.name)}
                                        </div>

                                        <div class="person-availability">
                                            ${
                                                person.availability
                                                    ? `⌁ ${esc(person.availability)}`
                                                    : "Availability not specified"
                                            }
                                        </div>

                                    </div>
                                `
                            ).join("")}
                        </div>
                      `
                    : `
                        <div class="meta">
                            No people were identified.
                        </div>
                      `
            }

        </div>


        <!-- NOTES -->

        ${
            notes.length
                ? `
                    <div class="dashboard-section">

                        <h3>
                            NOTES
                        </h3>

                        ${notes.map(
                            note => `
                                <div class="note">
                                    ${esc(note)}
                                </div>
                            `
                        ).join("")}

                    </div>
                  `
                : ""
        }


        <!-- VERIFY -->

        ${
            uncertainties.length
                ? `
                    <div class="dashboard-section">

                        <h3>
                            VERIFY WITH HUMAN
                        </h3>

                        ${uncertainties.map(
                            item => `
                                <div class="alert">
                                    ${esc(item)}
                                </div>
                            `
                        ).join("")}

                    </div>
                  `
                : ""
        }

    `;
}


/* ============================================================
   ATTENTION
============================================================ */

function renderAttention(
    tasks,
    conflicts
) {

    const items = [];


    /*
     * Conflicts
     */

    conflicts.forEach(
        conflict => {

            items.push({
                type: "conflict",
                text: conflict.message
            });

        }
    );


    /*
     * Unassigned tasks
     */

    tasks.forEach(
        task => {

            if (
                !task.assignee &&
                task.priority === "high"
            ) {

                items.push({
                    type: "task",
                    text:
                        `High-priority task “${task.title}” needs an owner.`
                });

            }

        }
    );


    if (!items.length) {

        return `
            <div class="attention-box"
                 style="background:#f1f7f2;border-color:#c9ddce;">

                <div
                    class="attention-title"
                    style="color:var(--green);"
                >
                    ✓ Nothing urgent detected
                </div>

                <div class="attention-item">
                    Current rules found no immediate
                    coordination issues.
                </div>

            </div>
        `;
    }


    return `
        <div class="attention-box">

            <div class="attention-title">
                ⚠ NEEDS ATTENTION · ${items.length}
            </div>

            ${items.map(
                item => `
                    <div class="attention-item">
                        <span>•</span>
                        <span>
                            ${esc(item.text)}
                        </span>
                    </div>
                `
            ).join("")}

        </div>
    `;
}


/* ============================================================
   TASK CARD
============================================================ */

function renderTask(
    task,
    index
) {

    const review =
        task.review || "pending";


    return `
        <div
            class="task ${review}"
            id="task-${index}"
        >

            <div class="task-main">

                <div class="task-left">

                    <div class="task-title">

                        ${esc(task.title)}

                        <span class="review-state state-${review}">
                            ${review}
                        </span>

                    </div>

                    <div class="meta">

                        ${
                            task.assignee
                                ? `👤 ${esc(task.assignee)}`
                                : "👤 Unassigned"
                        }

                        ${
                            task.deadline_text
                                ? ` · ⏱ ${esc(task.deadline_text)}`
                                : ""
                        }

                    </div>

                </div>


                <span
                    class="priority ${esc(task.priority)}"
                >
                    ${esc(task.priority)}
                </span>

            </div>


            <div class="task-actions">

                <button
                    class="approve"
                    onclick="reviewTask(${index}, 'approved')"
                >
                    ✓ Approve
                </button>

                <button
                    class="edit"
                    onclick="editTask(${index})"
                >
                    ✎ Edit
                </button>

                <button
                    class="reject"
                    onclick="reviewTask(${index}, 'rejected')"
                >
                    × Reject
                </button>

            </div>

        </div>
    `;
}


/* ============================================================
   REVIEW
============================================================ */

window.reviewTask = function(
    index,
    state
) {

    if (!latest?.tasks?.[index]) {
        return;
    }


    latest.tasks[index].review =
        state;


    render({
        data: latest,
        mode: "local-ai",
        model: "reviewed"
    });
};


/* ============================================================
   APPROVE ALL
============================================================ */

window.approveAll = function() {

    if (!latest?.tasks) {
        return;
    }


    latest.tasks.forEach(
        task => {

            if (
                task.review !== "rejected"
            ) {

                task.review =
                    "approved";
            }

        }
    );


    render({
        data: latest,
        mode: "local-ai",
        model: "reviewed"
    });
};


/* ============================================================
   EDIT TASK
============================================================ */

window.editTask = function(
    index
) {

    const task =
        latest?.tasks?.[index];


    if (!task) {
        return;
    }


    const element =
        document.querySelector(
            `#task-${index}`
        );


    if (!element) {
        return;
    }


    element.insertAdjacentHTML(
        "beforeend",
        `
            <div class="edit-grid">

                <input
                    id="edit-title-${index}"
                    value="${esc(task.title)}"
                    placeholder="Task title"
                >

                <input
                    id="edit-assignee-${index}"
                    value="${esc(task.assignee || "")}"
                    placeholder="Assignee"
                >

                <input
                    id="edit-deadline-${index}"
                    value="${esc(task.deadline_text || "")}"
                    placeholder="Deadline"
                >

                <select
                    id="edit-priority-${index}"
                >

                    <option
                        value="low"
                        ${task.priority === "low" ? "selected" : ""}
                    >
                        Low
                    </option>

                    <option
                        value="medium"
                        ${task.priority === "medium" ? "selected" : ""}
                    >
                        Medium
                    </option>

                    <option
                        value="high"
                        ${task.priority === "high" ? "selected" : ""}
                    >
                        High
                    </option>

                </select>

            </div>

            <button
                class="edit-save"
                onclick="saveEdit(${index})"
            >
                Save edit
            </button>
        `
    );
};


/* ============================================================
   SAVE EDIT
============================================================ */

window.saveEdit = function(
    index
) {

    const task =
        latest?.tasks?.[index];


    if (!task) {
        return;
    }


    const title =
        document.querySelector(
            `#edit-title-${index}`
        );

    const assignee =
        document.querySelector(
            `#edit-assignee-${index}`
        );

    const deadline =
        document.querySelector(
            `#edit-deadline-${index}`
        );

    const priority =
        document.querySelector(
            `#edit-priority-${index}`
        );


    if (!title?.value.trim()) {

        alert(
            "Task title cannot be empty."
        );

        return;
    }


    task.title =
        title.value.trim();

    task.assignee =
        assignee.value.trim()
            || null;

    task.deadline_text =
        deadline.value.trim()
            || null;

    task.priority =
        priority.value;

    /*
     * Editing means the human has reviewed it.
     */

    task.review =
        "approved";


    render({
        data: latest,
        mode: "local-ai",
        model: "reviewed"
    });
};


/* ============================================================
   CONFLICT CARD
============================================================ */

function renderConflict(
    conflict
) {

    const high =
        conflict.severity === "high";


    return `
        <div class="alert ${high ? "high-alert" : ""}">

            <strong>
                ${high ? "⚠" : "•"}
                ${esc(conflict.type)}
            </strong>

            <br>

            ${esc(conflict.message)}

        </div>
    `;
}


/* ============================================================
   TIMELINE
============================================================ */

function renderTimeline(
    tasks
) {

    const resolved =
        tasks
            .filter(
                task => task.deadline_iso
            )
            .sort(
                (a, b) =>
                    a.deadline_iso.localeCompare(
                        b.deadline_iso
                    )
            );


    const unresolved =
        tasks.filter(
            task =>
                !task.deadline_iso &&
                task.deadline_text
        );


    let html = "";


    if (resolved.length) {

        html += `
            <div class="timeline">

                ${resolved.map(
                    task => `
                        <div class="timeline-item">

                            <div class="timeline-time">
                                ${esc(task.deadline_iso)}
                            </div>

                            <div class="timeline-task">
                                ${esc(task.title)}
                            </div>

                            <div class="timeline-person">
                                ${
                                    task.assignee
                                        ? esc(task.assignee)
                                        : "Unassigned"
                                }
                            </div>

                        </div>
                    `
                ).join("")}

            </div>
        `;
    }


    if (unresolved.length) {

        html += `
            <div class="unresolved">

                <b>
                    Unresolved deadlines
                </b>

                <br><br>

                ${unresolved.map(
                    task => `
                        • ${esc(task.title)}
                        — ${esc(task.deadline_text)}
                        <br>
                    `
                ).join("")}

                <br>

                Co-ordina keeps relative or
                incomplete dates unresolved instead
                of inventing calendar dates.

            </div>
        `;
    }


    if (!html) {

        html = `
            <div class="meta">
                No deadlines were identified.
            </div>
        `;
    }


    return html;
}


/* ============================================================
   SAVE EVENT
============================================================ */

$("#saveBtn").onclick =
    async () => {

        if (!latest) {
            return;
        }


        const tasks =
            latest.tasks || [];


        const approved =
            tasks.filter(
                task =>
                    task.review !== "rejected"
            );


        const pending =
            tasks.filter(
                task =>
                    task.review === "pending"
            );


        if (!approved.length) {

            alert(
                "There are no tasks available to save."
            );

            return;
        }


        if (pending.length) {

            const proceed =
                confirm(
                    `${pending.length} task(s) have not been explicitly reviewed.\n\nSave them anyway?`
                );


            if (!proceed) {
                return;
            }
        }


        const eventName =
            $("#eventName")
                .value
                .trim()
            || "Untitled event";


        const saveButton =
            $("#saveBtn");


        saveButton.disabled =
            true;

        saveButton.textContent =
            "Saving…";


        try {

            const response =
                await fetch(
                    "/api/events",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type":
                                "application/json"
                        },

                        body: JSON.stringify({
                            name: eventName,

                            source:
                                input.value,

                            data: {
                                ...latest,

                                tasks:
                                    approved.map(
                                        task => {

                                            const copy =
                                                {...task};

                                            delete copy.review;

                                            return copy;
                                        }
                                    )
                            }
                        })
                    }
                );


            const data =
                await response.json();


            if (!response.ok) {

                throw new Error(
                    data.error ||
                    "Save failed."
                );
            }


            saveButton.textContent =
                "Saved ✓";


            setTimeout(
                () => {

                    saveButton.textContent =
                        "Save reviewed plan";

                    saveButton.disabled =
                        false;

                },
                1800
            );


        } catch (error) {

            alert(
                error.message
            );

            saveButton.disabled =
                false;

            saveButton.textContent =
                "Save reviewed plan";
        }
    };


/* ============================================================
   INITIAL STATE
============================================================ */

updateCount();