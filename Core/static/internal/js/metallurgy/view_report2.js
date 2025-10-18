// Chart Render
document.addEventListener("DOMContentLoaded", function () {
  const depths = JSON.parse(document.getElementById("depth-data").textContent);
  const pcdValues = JSON.parse(document.getElementById("pcd-data").textContent);
  const ctx = document.getElementById("caseDepthChart").getContext("2d");
  new Chart(ctx, {
    type: "line",
    data: {
      labels: depths.map(Number),
      datasets: [
        {
          label: "Root Dia",
          data: pcdValues.map(Number),
          borderColor: "blue",
          backgroundColor: "blue",
          fill: false,
        },
        {
          label: "Cut Off Value",
          data: Array(depths.length).fill(500),
          borderColor: "brown",
          backgroundColor: "brown",
          fill: false,
        },
      ],
    },
  });
});
document.addEventListener("DOMContentLoaded", function () {
  // Utility function to show image in modal
  function showImageInModal(src) {
    const modalImg = document.getElementById("modalImage");
    modalImg.src = src;
    const modal = new bootstrap.Modal(document.getElementById("imageModal"));
    modal.show();
  }

  // IDs of static images to make clickable
  const imageSelectors = [
    "partImage",
    "micro_photo_case",
    "micro_photo_core",
    "micro_other",
  ];

  imageSelectors.forEach((id) => {
    const img = document.getElementById(id);
    if (img) {
      img.style.cursor = "pointer"; // Make it look clickable
      img.addEventListener("click", function () {
        showImageInModal(this.src);
      });
    }
  });
});
document.getElementById("pdfBtn").addEventListener("click", async function () {
  const { jsPDF } = window.jspdf;
  const pdf = new jsPDF("p", "mm", "a4");
  const reportNo = "{{ report.ticket.report_register_no }}";
  // Convert chart to image first
  const chartImage = document
    .getElementById("caseDepthChart")
    .toDataURL("image/png");
  document.querySelector(
    "#mainPage #caseDepthChart"
  ).outerHTML = `<img src="${chartImage}" style="width:350px;height:200px;margin:auto;">`;
  const pageWidth = pdf.internal.pageSize.getWidth();
  const pageHeight = pdf.internal.pageSize.getHeight();
  const margin = 5; // 5mm margins
  // MAIN PAGE (Higher resolution capture)
  const mainCanvas = await html2canvas(document.getElementById("mainPage"), {
    scale: 3, // Higher scale for sharper text/images
    useCORS: true,
  });
  pdf.addImage(
    mainCanvas.toDataURL("image/png"), // Use PNG for lossless quality
    "PNG",
    margin,
    margin,
    pageWidth - 2 * margin,
    pageHeight - 2 * margin
  );
  // MICRO PAGE (Higher resolution capture)
  const microCanvas = await html2canvas(document.getElementById("microPage"), {
    scale: 3,
    useCORS: true,
  });
  let imgWidth = pageWidth - 2 * margin;
  let imgHeight = (microCanvas.height * imgWidth) / microCanvas.width;
  if (imgHeight > pageHeight - 2 * margin) {
    imgHeight = pageHeight - 2 * margin;
    imgWidth = (microCanvas.width * imgHeight) / microCanvas.height;
  }
  pdf.addPage();
  pdf.addImage(
    microCanvas.toDataURL("image/png"), // PNG preserves sharpness
    "PNG",
    margin,
    margin,
    imgWidth,
    imgHeight
  );
  pdf.save(`${reportNo}.pdf`);
});
// Print
document.getElementById("printBtn").addEventListener("click", function () {
  const chartImage = document
    .getElementById("caseDepthChart")
    .toDataURL("image/png");
  document.querySelector(
    "#mainPage #caseDepthChart"
  ).outerHTML = `<img src="${chartImage}" style="width:350px;height:200px;display:block;margin:10px auto;">`;
  const printWindow = window.open("", "_blank");
  printWindow.document.write(`
    <html>
    <head>
        <title>Print</title>
        <link rel="stylesheet" href="{% static 'internal/css/metallurgy/metallurgy_operator.css' %}">
        <style>
            /* ✅ Header Centering */
            h1, h2, h3, .header, .main-header, .page-title {
                text-align: center;
                margin: 0;
                padding: 2px 0;
            }
            /* ✅ A4 Page with Small Margin (like your screenshot) */
            @page {
                size: A4;
                margin: 5mm 8mm;  /* top-bottom 5mm, left-right 8mm */
            }
            body {
                font-family: Arial, sans-serif;
                font-size: 12px;
                margin: 0;
                padding: 0;
            }
            /* ✅ Fit inside page exactly */
            .pdf-page {
                width: 100%;
                max-width: 185mm;   /* inside A4 safe zone */
                margin: auto;
                padding: 0;
                page-break-inside: avoid;
            }
            /* ✅ Tables look aligned & fit page */
            table {
                width: 100%;
                border-collapse: collapse;
                font-size: 11px;
                table-layout: fixed;
                word-wrap: break-word;
            }
            table th, table td {
                border: 1px solid #000;
                padding: 4px;
                text-align: center;
            }
            /* ✅ Chart scaling & centering */
            img, canvas {
                max-width: 100%;
                height: auto;
                display: block;
                margin: 8px auto;
            }
        </style>
    </head>
    <body>
        <div class="pdf-page">
            ${document.getElementById("mainPage").outerHTML}
        </div>
        <div class="pdf-page">
            ${document.getElementById("microPage").outerHTML}
        </div>
    </body>
    </html>
    `);
  printWindow.document.close();
  printWindow.print();
});

// Excel
document.getElementById("excelBtn").addEventListener("click", function () {
  const chartImage = document
    .getElementById("caseDepthChart")
    .toDataURL("image/png");
  fetch(
    "{% url 'export_metallurgy_excel' report.ticket.report_register_no %}",
    {
      method: "POST",
      headers: {
        "X-CSRFToken": "{{ csrf_token }}",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ chart: chartImage }),
    }
  )
    .then((res) => res.blob())
    .then((blob) => {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = `Metallurgy_Report_{{ report.ticket.report_register_no }}.xlsx`;
      link.click();
    });
});

window.addEventListener("DOMContentLoaded", () => {
  // Select all <td> elements in the OBSERVATION row that have data-min and data-max
  const obsCells = document.querySelectorAll(
    'tr:has(td[style*="font-weight:bold;"]) + tr td[data-min][data-max]'
  );
  obsCells.forEach((td) => {
    const min = parseFloat(td.getAttribute("data-min"));
    const max = parseFloat(td.getAttribute("data-max"));
    // Extract numeric value from cell text (remove units like 'mm' if present)
    const text = td.textContent.trim();
    const val = parseFloat(text);
    if (isNaN(val) || isNaN(min) || isNaN(max)) return;
    if (val < min || val > max) {
      // Highlight cell if out of spec
      td.style.backgroundColor = "#ffe6e6"; // light red background
      td.style.border = "2px solid red";
      td.title = `Value ${val} out of spec range (${min} - ${max})`;
    }
  });
});
window.addEventListener("DOMContentLoaded", () => {
  // Find the <td> that contains the disposition text
  // We know the table row has <td><strong>Disposition</strong></td> and next <td> with the value
  const rows = document.querySelectorAll("table tr");
  let dispositionTd = null;
  rows.forEach((row) => {
    const firstTd = row.querySelector("td:first-child");
    if (firstTd && firstTd.textContent.trim().toLowerCase() === "disposition") {
      dispositionTd = firstTd.nextElementSibling;
    }
  });
  if (!dispositionTd) return;
  const text = dispositionTd.textContent.trim().toUpperCase();
  dispositionTd.style.fontWeight = "bold";
  if (text === "COMPLETED") {
    dispositionTd.style.backgroundColor = "#198754"; // Bootstrap green
    dispositionTd.style.color = "white";
  } else if (text === "IN PROGRESS") {
    dispositionTd.style.backgroundColor = "#dd3434"; // Bootstrap red
    dispositionTd.style.color = "white";
  } else if (text === "HOLD") {
    dispositionTd.style.backgroundColor = "#ffc107"; // Bootstrap yellow
    dispositionTd.style.color = "black";
  } else {
    // Reset styles if unknown
    dispositionTd.style.backgroundColor = "";
    dispositionTd.style.color = "";
    dispositionTd.style.fontWeight = "";
  }
});
