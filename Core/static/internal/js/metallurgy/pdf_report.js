/* pdf_report.js – chart + A4 portrait PDF */
(function () {
  "use strict";

  const SCALE = 2;
  const QUALITY = 0.88;

  const $ = (id) => document.getElementById(id);

  function getReportNo() {
    const el = $("reportMeta");
    return el ? el.getAttribute("data-report-no") : "report";
  }

  function readJson(id) {
    const el = $(id);
    if (!el) return null;
    try {
      return JSON.parse(el.textContent || el.innerHTML);
    } catch (_) {
      return null;
    }
  }

  function downscale(canvas, maxPx) {
    if (canvas.width <= maxPx) return canvas;
    const ratio = maxPx / canvas.width;
    const w = maxPx;
    const h = Math.round(canvas.height * ratio);
    const c = document.createElement("canvas");
    c.width = w;
    c.height = h;
    const ctx = c.getContext("2d");
    ctx.fillStyle = "#fff";
    ctx.fillRect(0, 0, w, h);
    ctx.drawImage(canvas, 0, 0, w, h);
    return c;
  }

  function fitToA4(canvas) {
    const pageW = 2100;
    const pageH = 2970;
    const margin = 35;
    const maxW = pageW - margin * 2;
    const maxH = pageH - margin * 2;
    const ratio = Math.min(maxW / canvas.width, maxH / canvas.height);
    const w = canvas.width * ratio;
    const h = canvas.height * ratio;
    const x = (pageW - w) / 2;
    const y = (pageH - h) / 2;

    const out = document.createElement("canvas");
    out.width = pageW;
    out.height = pageH;
    const ctx = out.getContext("2d");
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, pageW, pageH);
    ctx.drawImage(canvas, x, y, w, h);
    return out;
  }

  function buildChart() {
    const canvas = $("traverseChart");
    if (!canvas || typeof Chart === "undefined") return;

    const depths = readJson("chartDepths") || [];
    const series = readJson("chartSeries") || [];
    const cutoff = readJson("chartCutoff") || 550;
    const colours = ["#1f77b4", "#d62728", "#2ca02c", "#ff7f0e", "#9467bd"];

    const datasets = series.map((s, i) => ({
      label: s.label,
      data: s.values.map((v) => (v === "" ? null : parseFloat(v))),
      borderColor: colours[i % colours.length],
      backgroundColor: colours[i % colours.length],
      fill: false,
      tension: 0.3,
      borderWidth: 3,
      pointRadius: 4,
      pointHoverRadius: 5,
      spanGaps: true,
    }));

    datasets.push({
      label: "Cut Off (" + cutoff + ")",
      data: depths.map(function () {
        return cutoff;
      }),
      borderColor: "#7f7f7f",
      borderDash: [4, 3],
      borderWidth: 2,
      pointRadius: 0,
      fill: false,
    });

    new Chart(canvas.getContext("2d"), {
      type: "line",
      data: { labels: depths, datasets: datasets },
      options: {
        animation: false,
        responsive: true,
        maintainAspectRatio: false,
        backgroundColor: "#ffffff",
        plugins: {
          legend: {
            labels: {
              color: "#000",
              font: {
                size: 9,
                weight: "bold",
              },
            },
          },
        },
        scales: {
          x: {
            title: { display: true, text: "Distance (mm)", font: { size: 8 } },
            ticks: {
              color: "#000",
              font: {
                size: 9,
                weight: "bold",
              },
            },
            border: {
              color: "#000",
              width: 2,
            },
          },
          y: {
            title: { display: true, text: "HV", font: { size: 8 } },
            min: 0,
            max: 1000,
            ticks: { color: "#000", font: { size: 9 }, stepSize: 200 },
            border: {
              color: "#000",
              width: 2,
            },
          },
        },
      },
    });
  }

  function setLoading(state) {
    const btn = $("btnDownload");
    if (btn) btn.disabled = !!state;
  }

  async function downloadPdf() {
    const toolbar = document.querySelector(".toolbar");
    const jsPDF = (window.jspdf || {}).jsPDF;

    if (!jsPDF || typeof html2canvas === "undefined") {
      alert("PDF libraries not loaded.");
      return;
    }

    const page = $("page1");
    if (!page) {
      alert("Report content not found.");
      return;
    }

    if (toolbar) toolbar.style.visibility = "hidden";
    setLoading(true);

    try {
      const rawCanvas = await html2canvas(page, {
        scale: SCALE,
        useCORS: true,
        allowTaint: true,
        backgroundColor: "#ffffff",
        logging: false,
        imageTimeout: 15000,
        removeContainer: true,
      });

      const canvas = downscale(rawCanvas, 2200);
      const fitted = fitToA4(canvas);

      const imgData = fitted.toDataURL("image/jpeg", QUALITY);

      const pdf = new jsPDF("p", "mm", "a4");
      pdf.addImage(imgData, "JPEG", 0, 0, 210, 297);

      pdf.save("Metallurgy_Report_" + getReportNo() + ".pdf");
    } catch (err) {
      console.error(
        "ERROR: " + err.message + " (" + err.name + "). Inform the user.",
      );
      alert("PDF generation failed.");
    } finally {
      if (toolbar) toolbar.style.visibility = "";
      setLoading(false);
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    buildChart();

    setTimeout(downloadPdf, 600);

    const btnDownload = $("btnDownload");
    const btnClose = $("btnClose");

    if (btnDownload) btnDownload.addEventListener("click", downloadPdf);
    if (btnClose)
      btnClose.addEventListener("click", function () {
        window.close();
      });
  });
})();
