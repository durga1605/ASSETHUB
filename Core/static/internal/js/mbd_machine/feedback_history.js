function getDetailUrl(responseId) {
  const config = document.getElementById("feedbackHistoryConfig");
  if (!config) {
    return "";
  }
  return config.dataset.detailUrlBase.replace(
    "00000000-0000-0000-0000-000000000000",
    responseId,
  );
}

function formatAnswerValue(value) {
  if (Array.isArray(value)) {
    return value.join(", ");
  }
  if (value === null || value === undefined) {
    return "-";
  }
  return String(value);
}

document.addEventListener("DOMContentLoaded", function () {
  const detailModalEl = document.getElementById("feedbackDetailModal");
  const detailModal = detailModalEl ? new bootstrap.Modal(detailModalEl) : null;
  const detailBody = document.getElementById("feedbackDetailBody");

  document.querySelectorAll(".view-feedback-detail-btn").forEach((button) => {
    button.addEventListener("click", function () {
      const responseId = button.dataset.responseId;
      if (!responseId || !detailBody) {
        return;
      }

      fetch(getDetailUrl(responseId), {
        credentials: "same-origin",
        headers: { "X-Requested-With": "XMLHttpRequest" },
      })
        .then((response) => response.json())
        .then((data) => {
          if (!data.ok) {
            detailBody.textContent = data.message || "Unable to load details.";
            if (detailModal) {
              detailModal.show();
            }
            return;
          }

          let html = `<p><strong>Machine UUID:</strong> ${data.response.machine_id}</p>`;
          html += `<p><strong>Submitted:</strong> ${data.response.submitted_at}</p>`;
          html += `<p><strong>By:</strong> ${data.response.submitted_by}</p><hr>`;

          data.answers.forEach((item) => {
            html += `<div class="feedback-detail-item">`;
            html += `<div class="fw-bold">${item.question}</div>`;
            html += `<div>${formatAnswerValue(item.value)}</div>`;
            html += `</div>`;
          });

          detailBody.innerHTML = html;
          if (detailModal) {
            detailModal.show();
          }
        })
        .catch(() => {
          detailBody.textContent = "Unable to load feedback details.";
          if (detailModal) {
            detailModal.show();
          }
        });
    });
  });
});
