function getCsrfToken() {
  const tokenInput = document.querySelector("[name=csrfmiddlewaretoken]");
  return tokenInput ? tokenInput.value : "";
}

function getFeedbackConfig() {
  return document.getElementById("machineFeedbackConfig");
}

function buildMachineUrl(base, machineId) {
  if (!base) {
    return "";
  }
  return base.replace("00000000-0000-0000-0000-000000000000", machineId);
}

function renderQuestionInput(question, container) {
  container.innerHTML = "";
  const wrapper = document.createElement("div");
  wrapper.className = "feedback-question-input";

  const label = document.createElement("label");
  label.className = "form-label fw-bold";
  label.textContent = question.text;
  if (question.required) {
    const req = document.createElement("span");
    req.className = "text-danger";
    req.textContent = " *";
    label.appendChild(req);
  }
  wrapper.appendChild(label);

  let inputEl = null;
  const type = question.type;
  const options = Array.isArray(question.options) ? question.options : [];

  if (type === "short_answer") {
    inputEl = document.createElement("input");
    inputEl.type = "text";
    inputEl.className = "form-control";
    inputEl.maxLength = 255;
  } else if (type === "paragraph") {
    inputEl = document.createElement("textarea");
    inputEl.className = "form-control";
    inputEl.rows = 4;
  } else if (type === "star_rating") {
    inputEl = document.createElement("select");
    inputEl.className = "form-select";
    const empty = document.createElement("option");
    empty.value = "";
    empty.textContent = "Select rating";
    inputEl.appendChild(empty);
    for (let star = 1; star <= 5; star += 1) {
      const opt = document.createElement("option");
      opt.value = String(star);
      opt.textContent = `${star} Star${star > 1 ? "s" : ""}`;
      inputEl.appendChild(opt);
    }
  } else if (type === "radio") {
    inputEl = document.createElement("div");
    options.forEach((optionText, index) => {
      const id = `q_${question.id}_radio_${index}`;
      const row = document.createElement("div");
      row.className = "form-check";
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.className = "form-check-input";
      radio.name = `q_${question.id}`;
      radio.id = id;
      radio.value = optionText;
      const radioLabel = document.createElement("label");
      radioLabel.className = "form-check-label";
      radioLabel.setAttribute("for", id);
      radioLabel.textContent = optionText;
      row.appendChild(radio);
      row.appendChild(radioLabel);
      inputEl.appendChild(row);
    });
  } else if (type === "checkbox" || type === "multi_select") {
    inputEl = document.createElement("div");
    options.forEach((optionText, index) => {
      const id = `q_${question.id}_${type}_${index}`;
      const row = document.createElement("div");
      row.className = "form-check";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.className = "form-check-input";
      checkbox.name = `q_${question.id}`;
      checkbox.id = id;
      checkbox.value = optionText;
      const checkboxLabel = document.createElement("label");
      checkboxLabel.className = "form-check-label";
      checkboxLabel.setAttribute("for", id);
      checkboxLabel.textContent = optionText;
      row.appendChild(checkbox);
      row.appendChild(checkboxLabel);
      inputEl.appendChild(row);
    });
  } else {
    inputEl = document.createElement("input");
    inputEl.type = "text";
    inputEl.className = "form-control";
  }

  inputEl.dataset.questionId = String(question.id);
  inputEl.dataset.questionType = type;
  wrapper.appendChild(inputEl);
  container.appendChild(wrapper);
}

function collectAnswerValue(questionType, container) {
  if (questionType === "radio") {
    const selected = container.querySelector("input[type='radio']:checked");
    return selected ? selected.value : "";
  }
  if (questionType === "checkbox" || questionType === "multi_select") {
    return Array.from(
      container.querySelectorAll("input[type='checkbox']:checked"),
    ).map((el) => el.value);
  }
  const field = container.querySelector(
    "input.form-control, textarea.form-control, select.form-select",
  );
  return field ? field.value : "";
}

function initMachineFeedbackWizard() {
  const config = getFeedbackConfig();
  if (!config) {
    return;
  }

  const questionsBase = config.dataset.questionsUrlBase || "";
  const submitBase = config.dataset.submitUrlBase || "";
  const historyUrl =
    config.dataset.historyUrl || "/core/machine-feedback/history/";

  const modalEl = document.getElementById("machineFeedbackModal");
  if (!modalEl) {
    return;
  }
  const feedbackModal = new bootstrap.Modal(modalEl);

  const questionTitle = document.getElementById("feedbackQuestionTitle");
  const questionProgress = document.getElementById("feedbackQuestionProgress");
  const questionContainer = document.getElementById(
    "feedbackQuestionContainer",
  );
  const prevBtn = document.getElementById("feedbackPrevBtn");
  const nextBtn = document.getElementById("feedbackNextBtn");
  const submitBtn = document.getElementById("feedbackSubmitBtn");
  const historyBtn = document.getElementById("feedbackHistoryBtn");
  const machineLabel = document.getElementById("feedbackMachineLabel");

  let questions = [];
  let currentIndex = 0;
  let activeMachineId = "";
  const answers = {};

  function resetWizard() {
    questions = [];
    currentIndex = 0;
    activeMachineId = "";
    Object.keys(answers).forEach((key) => delete answers[key]);
    if (questionContainer) {
      questionContainer.innerHTML = "";
    }
    if (questionProgress) {
      questionProgress.textContent = "";
    }
    if (questionTitle) {
      questionTitle.textContent = "";
    }
    if (machineLabel) {
      machineLabel.textContent = "";
    }
  }

  function updateNavButtons() {
    if (!prevBtn || !nextBtn || !submitBtn) {
      return;
    }
    prevBtn.disabled = currentIndex === 0;
    const isLast = currentIndex >= questions.length - 1;
    nextBtn.classList.toggle("d-none", isLast);
    submitBtn.classList.toggle("d-none", !isLast);
  }

  function persistCurrentAnswer() {
    const question = questions[currentIndex];
    if (!question || !questionContainer) {
      return;
    }
    answers[question.id] = collectAnswerValue(question.type, questionContainer);
  }

  function showQuestion(index) {
    if (!questions.length || !questionContainer) {
      return;
    }
    currentIndex = index;
    const question = questions[currentIndex];
    if (questionTitle) {
      questionTitle.textContent = question.text;
    }
    if (questionProgress) {
      questionProgress.textContent = `Question ${currentIndex + 1} of ${questions.length}`;
    }
    renderQuestionInput(question, questionContainer);

    const saved = answers[question.id];
    if (saved !== undefined) {
      if (question.type === "radio") {
        questionContainer
          .querySelectorAll("input[type='radio']")
          .forEach((radioEl) => {
            if (radioEl.value === String(saved)) {
              radioEl.checked = true;
            }
          });
      } else if (
        question.type === "checkbox" ||
        question.type === "multi_select"
      ) {
        const values = Array.isArray(saved) ? saved : [];
        values.forEach((value) => {
          questionContainer
            .querySelectorAll("input[type='checkbox']")
            .forEach((checkboxEl) => {
              if (checkboxEl.value === String(value)) {
                checkboxEl.checked = true;
              }
            });
        });
      } else {
        const field = questionContainer.querySelector(
          "input.form-control, textarea.form-control, select.form-select",
        );
        if (field) {
          field.value = saved;
        }
      }
    }
    updateNavButtons();
  }

  function openFeedback(machineId, machineName, machineUniqueId) {
    resetWizard();
    activeMachineId = machineId;
    if (machineLabel) {
      machineLabel.textContent = `${machineName || ""} (${machineUniqueId || ""})`;
    }
    if (historyBtn) {
      historyBtn.href = `${historyUrl}?machine_id=${encodeURIComponent(machineId)}`;
    }

    fetch(buildMachineUrl(questionsBase, machineId), {
      credentials: "same-origin",
      headers: { "X-Requested-With": "XMLHttpRequest" },
    })
      .then((response) => response.json())
      .then((data) => {
        if (!data.ok) {
          window.alert(data.message || "Unable to load feedback questions.");
          return;
        }
        questions = data.questions || [];
        if (!questions.length) {
          window.alert(
            "No feedback questions configured. Add them in Feedback Question Master.",
          );
          return;
        }
        showQuestion(0);
        feedbackModal.show();
      })
      .catch(() => {
        window.alert("Unable to load feedback questions.");
      });
  }

  document.querySelectorAll(".feedback-btn").forEach((button) => {
    button.addEventListener("click", function () {
      const dropdown = button.closest(".dropdown");
      if (dropdown) {
        const toggle = dropdown.querySelector('[data-bs-toggle="dropdown"]');
        if (toggle) {
          bootstrap.Dropdown.getOrCreateInstance(toggle).hide();
        }
      }
      openFeedback(
        button.dataset.id,
        button.dataset.machineName,
        button.dataset.machineId,
      );
    });
  });

  if (prevBtn) {
    prevBtn.addEventListener("click", function () {
      persistCurrentAnswer();
      if (currentIndex > 0) {
        showQuestion(currentIndex - 1);
      }
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener("click", function () {
      persistCurrentAnswer();
      const question = questions[currentIndex];
      const value = answers[question.id];
      if (
        question.required &&
        (value === "" ||
          value === null ||
          (Array.isArray(value) && !value.length))
      ) {
        window.alert("Please answer this required question.");
        return;
      }
      if (currentIndex < questions.length - 1) {
        showQuestion(currentIndex + 1);
      }
    });
  }

  if (submitBtn) {
    submitBtn.addEventListener("click", function () {
      persistCurrentAnswer();
      const payload = {
        answers: questions.map((question) => ({
          question_id: question.id,
          value: answers[question.id],
        })),
      };

      submitBtn.disabled = true;
      fetch(buildMachineUrl(submitBase, activeMachineId), {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-Requested-With": "XMLHttpRequest",
          "X-CSRFToken": getCsrfToken(),
        },
        body: JSON.stringify(payload),
      })
        .then((response) => response.json())
        .then((data) => {
          submitBtn.disabled = false;
          if (!data.ok) {
            window.alert(data.message || "Unable to submit feedback.");
            return;
          }
          feedbackModal.hide();
          window.alert(data.message || "Feedback submitted successfully.");
        })
        .catch(() => {
          submitBtn.disabled = false;
          window.alert("Unable to submit feedback.");
        });
    });
  }
}

document.addEventListener("DOMContentLoaded", initMachineFeedbackWizard);
