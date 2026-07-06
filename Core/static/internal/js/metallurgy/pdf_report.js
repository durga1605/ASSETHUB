/* pdf_report.js – chart + A4 portrait PDF */
(function () {
  "use strict";

  const CAPTURE_SCALE = 3;
  const A4_W_PX = 2480;
  const A4_H_PX = 3508;
  const MAX_PDF_BYTES = 9 * 1024 * 1024;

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

  function drawToA4(sourceCanvas) {
    const out = document.createElement("canvas");
    out.width = A4_W_PX;
    out.height = A4_H_PX;
    const ctx = out.getContext("2d");
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, A4_W_PX, A4_H_PX);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";

    const scale = Math.min(
      A4_W_PX / sourceCanvas.width,
      A4_H_PX / sourceCanvas.height,
    );
    const drawW = Math.round(sourceCanvas.width * scale);
    const drawH = Math.round(sourceCanvas.height * scale);
    const x = Math.round((A4_W_PX - drawW) / 2);
    const y = 0;

    ctx.drawImage(sourceCanvas, x, y, drawW, drawH);
    return out;
  }

  function resizeCanvas(sourceCanvas, maxWidth) {
    if (sourceCanvas.width <= maxWidth) {
      return sourceCanvas;
    }
    const ratio = maxWidth / sourceCanvas.width;
    const out = document.createElement("canvas");
    out.width = maxWidth;
    out.height = Math.round(sourceCanvas.height * ratio);
    const ctx = out.getContext("2d");
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, out.width, out.height);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(sourceCanvas, 0, 0, out.width, out.height);
    return out;
  }

  function estimateDataUrlBytes(dataUrl) {
    const base64 = dataUrl.split(",")[1] || "";
    return Math.ceil(base64.length * 0.75);
  }

  function encodeCanvas(canvas) {
    const qualities = [0.96, 0.94, 0.92, 0.9, 0.88, 0.86, 0.84, 0.82, 0.8];
    let working = canvas;

    for (let pass = 0; pass < 3; pass += 1) {
      for (let i = 0; i < qualities.length; i += 1) {
        const dataUrl = working.toDataURL("image/jpeg", qualities[i]);
        const bytes = estimateDataUrlBytes(dataUrl);
        if (bytes <= MAX_PDF_BYTES) {
          return { dataUrl: dataUrl, quality: qualities[i], bytes: bytes };
        }
      }
      working = resizeCanvas(working, Math.round(working.width * 0.9));
    }

    const fallback = working.toDataURL("image/jpeg", 0.78);
    return {
      dataUrl: fallback,
      quality: 0.78,
      bytes: estimateDataUrlBytes(fallback),
    };
  }

  let traverseChartInst = null;
  let traverseCanvasEl = null;
  let chartDisplayW = 0;
  let chartDisplayH = 0;

  /* ── Hardness Traverse chart rendering (balanced for half-page cell) ── */
  const CHART_DPI_SCALE = 4;
  const CHART_LINE_WIDTH = 4;
  const CHART_CUTOFF_WIDTH = 4;
  const CHART_AXIS_BORDER_WIDTH = 3;
  const CHART_GRID_WIDTH = 1.5;
  const CHART_TICK_WIDTH = 2;
  const CHART_TICK_LENGTH = 6;
  const CHART_TICK_SIZE = 10;
  const CHART_TITLE_SIZE = 10;
  const CHART_LEGEND_SIZE = 10;
  const CHART_LABEL_SIZE = 9;
  const CHART_POINT_RADIUS = 5;
  const CHART_AXIS_FONT = "Arial Black, Arial, Helvetica, sans-serif";
  const CHART_DATA_COLOR = "#0040c0";
  const CHART_CUTOFF_COLOR = "#555555";
  const CHART_AXIS_COLOR = "#000000";
  const CHART_GRID_COLOR = "#888888";
  let chartPngDataUrl = null;

  function measureChartBox(box) {
    if (!box) {
      return { w: 680, h: 260 };
    }
    const rect = box.getBoundingClientRect();
    const style = window.getComputedStyle(box);
    const padX = parseFloat(style.paddingLeft) + parseFloat(style.paddingRight);
    const padY = parseFloat(style.paddingTop) + parseFloat(style.paddingBottom);
    return {
      w: Math.max(Math.floor(rect.width - padX), 260),
      h: Math.max(Math.floor(rect.height - padY), 220),
    };
  }

  function computeYScale(series, cutoff) {
    const nums = [];
    series.forEach(function (s) {
      s.values.forEach(function (v) {
        if (v !== "" && v != null && !isNaN(parseFloat(v))) {
          nums.push(parseFloat(v));
        }
      });
    });
    nums.push(parseFloat(cutoff));
    if (!nums.length) {
      return { min: 0, max: 1000, stepSize: 200 };
    }
    let min = Math.min.apply(null, nums);
    let max = Math.max.apply(null, nums);
    const pad = Math.max((max - min) * 0.1, 20);
    min = Math.floor(min - pad);
    max = Math.ceil(max + pad);
    const range = max - min;
    const stepSize = range > 350 ? 100 : 50;
    min = Math.floor(min / stepSize) * stepSize;
    max = Math.ceil(max / stepSize) * stepSize;
    return { min: min, max: max, stepSize: stepSize };
  }

  function embedChartImage() {
    const canvas = traverseCanvasEl || $("traverseChart");
    if (!canvas || !traverseChartInst) {
      return;
    }
    traverseChartInst.update("none");
    traverseChartInst.resize(chartDisplayW, chartDisplayH);
    traverseChartInst.update("none");

    const old = $("traverseChartImg");
    if (old) {
      old.remove();
    }
    traverseCanvasEl = canvas;

    /* Export native-resolution PNG straight from the canvas buffer. */
    chartPngDataUrl = canvas.toDataURL("image/png");

    const img = document.createElement("img");
    img.id = "traverseChartImg";
    img.alt = "Hardness Traverse";
    img.src = chartPngDataUrl;
    img.setAttribute("width", String(chartDisplayW));
    img.setAttribute("height", String(chartDisplayH));
    img.style.setProperty("display", "block", "important");
    img.style.setProperty("margin", "0 auto", "important");
    img.style.setProperty("width", chartDisplayW + "px", "important");
    img.style.setProperty("height", chartDisplayH + "px", "important");
    img.style.setProperty("max-width", "100%", "important");
    img.style.setProperty("max-height", "100%", "important");
    img.style.setProperty("object-fit", "contain", "important");
    canvas.parentElement.replaceChild(img, canvas);
  }

  function getChartOverlayRect(pageEl, chartEl) {
    const pageRect = pageEl.getBoundingClientRect();
    const chartRect = chartEl.getBoundingClientRect();
    return {
      x: chartRect.left - pageRect.left,
      y: chartRect.top - pageRect.top,
      w: chartRect.width,
      h: chartRect.height,
    };
  }

  function compositeChartOnPage(pageCanvas, sourceCanvas, pageEl, overlayRect) {
    if (!chartPngDataUrl || !overlayRect.w || !overlayRect.h) {
      return pageCanvas;
    }

    const scale = Math.min(
      A4_W_PX / sourceCanvas.width,
      A4_H_PX / sourceCanvas.height,
    );
    const offsetX = Math.round((A4_W_PX - sourceCanvas.width * scale) / 2);
    const offsetY = 0;
    const pageW = pageEl.getBoundingClientRect().width;
    const pageH = pageEl.getBoundingClientRect().height;

    const dx = Math.round(
      offsetX + (overlayRect.x / pageW) * sourceCanvas.width * scale,
    );
    const dy = Math.round(
      offsetY + (overlayRect.y / pageH) * sourceCanvas.height * scale,
    );
    const dw = Math.round((overlayRect.w / pageW) * sourceCanvas.width * scale);
    const dh = Math.round(
      (overlayRect.h / pageH) * sourceCanvas.height * scale,
    );

    return new Promise(function (resolve) {
      const hiRes = new Image();
      hiRes.onload = function () {
        const ctx = pageCanvas.getContext("2d");
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(dx, dy, dw, dh);
        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
        ctx.drawImage(hiRes, dx, dy, dw, dh);
        resolve(pageCanvas);
      };
      hiRes.onerror = function () {
        resolve(pageCanvas);
      };
      hiRes.src = chartPngDataUrl;
    });
  }

  function restoreChartCanvas() {
    const img = $("traverseChartImg");
    const box = img && img.parentElement;
    if (img && traverseCanvasEl && box) {
      box.replaceChild(traverseCanvasEl, img);
    }
  }

  function buildChart() {
    const canvas = traverseCanvasEl || $("traverseChart");
    if (!canvas || typeof Chart === "undefined") return;

    if (traverseChartInst) {
      traverseChartInst.destroy();
      traverseChartInst = null;
    }

    traverseCanvasEl = canvas;
    if (window.ChartDataLabels) {
      Chart.register(ChartDataLabels);
    }

    const depths = readJson("chartDepths") || [];
    const series = readJson("chartSeries") || [];
    const cutoff = readJson("chartCutoff") || 550;
    const colours = ["#1565d8", "#d62728", "#2ca02c", "#ff7f0e", "#9467bd"];
    const seriesCount = series.length;
    const yScale = computeYScale(series, cutoff);

    const datasets = series.map((s, i) => {
      const colour = i === 0 ? CHART_DATA_COLOR : colours[i % colours.length];
      return {
        label: s.label,
        data: s.values.map((v) => (v === "" ? null : parseFloat(v))),
        borderColor: colour,
        backgroundColor: colour,
        fill: false,
        tension: 0.35,
        borderWidth: CHART_LINE_WIDTH,
        pointRadius: CHART_POINT_RADIUS,
        pointHoverRadius: CHART_POINT_RADIUS + 2,
        pointBorderWidth: 3,
        pointBorderColor: colour,
        pointBackgroundColor: colour,
        pointStyle: "circle",
        spanGaps: true,
      };
    });

    datasets.push({
      label: "Cut Off (" + cutoff + ")",
      data: depths.map(function () {
        return cutoff;
      }),
      borderColor: CHART_CUTOFF_COLOR,
      backgroundColor: CHART_CUTOFF_COLOR,
      borderDash: [12, 7],
      borderWidth: CHART_CUTOFF_WIDTH,
      pointRadius: 0,
      fill: false,
      tension: 0,
    });

    const box = canvas.parentElement;
    const dims = measureChartBox(box);
    chartDisplayW = dims.w;
    chartDisplayH = dims.h;

    canvas.style.setProperty("width", chartDisplayW + "px", "important");
    canvas.style.setProperty("height", chartDisplayH + "px", "important");
    canvas.width = chartDisplayW;
    canvas.height = chartDisplayH;

    const scaleFont = function (size) {
      return {
        size: size,
        weight: "bold",
        family: CHART_AXIS_FONT,
      };
    };

    const axisTickOpts = {
      color: CHART_AXIS_COLOR,
      padding: 6,
      lineWidth: CHART_TICK_WIDTH,
      tickLength: CHART_TICK_LENGTH,
      font: scaleFont(CHART_TICK_SIZE),
    };

    const axisBorderOpts = {
      color: CHART_AXIS_COLOR,
      width: CHART_AXIS_BORDER_WIDTH,
      display: true,
    };

    const gridOpts = {
      color: CHART_GRID_COLOR,
      lineWidth: CHART_GRID_WIDTH,
      drawTicks: true,
    };

    traverseChartInst = new Chart(canvas, {
      type: "line",
      data: { labels: depths, datasets: datasets },
      options: {
        animation: false,
        responsive: false,
        maintainAspectRatio: false,
        devicePixelRatio: CHART_DPI_SCALE,
        backgroundColor: "#ffffff",
        layout: { padding: { top: 28, right: 8, bottom: 6, left: 8 } },
        plugins: {
          datalabels: {
            display: function (ctx) {
              return (
                ctx.datasetIndex < seriesCount &&
                ctx.dataset.data[ctx.dataIndex] != null
              );
            },
            align: "top",
            anchor: "end",
            offset: 3,
            clamp: true,
            clip: false,
            color: CHART_AXIS_COLOR,
            font: scaleFont(CHART_LABEL_SIZE),
            formatter: function (value) {
              if (value == null || isNaN(value)) return "";
              return Math.round(value);
            },
          },
          legend: {
            position: "top",
            align: "center",
            labels: {
              color: CHART_AXIS_COLOR,
              boxWidth: 22,
              boxHeight: CHART_LINE_WIDTH,
              padding: 8,
              font: scaleFont(CHART_LEGEND_SIZE),
              usePointStyle: false,
            },
          },
        },
        scales: {
          x: {
            title: {
              display: true,
              text: "Distance (mm)",
              color: CHART_AXIS_COLOR,
              font: scaleFont(CHART_TITLE_SIZE),
              padding: { top: 8 },
            },
            ticks: Object.assign(
              { maxRotation: 0, autoSkip: true, maxTicksLimit: 10 },
              axisTickOpts,
            ),
            grid: gridOpts,
            border: axisBorderOpts,
          },
          y: {
            title: {
              display: true,
              text: "HV",
              color: CHART_AXIS_COLOR,
              font: scaleFont(CHART_TITLE_SIZE),
              padding: { bottom: 8 },
            },
            min: yScale.min,
            max: yScale.max,
            ticks: Object.assign({ stepSize: yScale.stepSize }, axisTickOpts),
            grid: gridOpts,
            border: axisBorderOpts,
          },
        },
      },
    });

    traverseChartInst.resize(chartDisplayW, chartDisplayH);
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

    restoreChartCanvas();
    await new Promise(function (resolve) {
      requestAnimationFrame(function () {
        requestAnimationFrame(resolve);
      });
    });
    buildChart();

    try {
      await new Promise(function (resolve) {
        setTimeout(resolve, 500);
      });

      embedChartImage();

      const chartImg = $("traverseChartImg");
      const chartOverlayRect =
        chartImg && page ? getChartOverlayRect(page, chartImg) : null;

      await new Promise(function (resolve) {
        setTimeout(resolve, 300);
      });

      const rawCanvas = await html2canvas(page, {
        scale: CAPTURE_SCALE,
        useCORS: true,
        allowTaint: true,
        backgroundColor: "#ffffff",
        logging: false,
        imageTimeout: 20000,
        removeContainer: true,
        scrollX: 0,
        scrollY: -window.scrollY,
        windowWidth: page.scrollWidth,
        windowHeight: page.scrollHeight,
      });

      const pageCanvas = drawToA4(rawCanvas);
      const finalCanvas = chartOverlayRect
        ? await compositeChartOnPage(
            pageCanvas,
            rawCanvas,
            page,
            chartOverlayRect,
          )
        : pageCanvas;
      const encoded = encodeCanvas(finalCanvas);

      const pdf = new jsPDF({
        orientation: "p",
        unit: "mm",
        format: "a4",
        compress: true,
      });
      pdf.addImage(encoded.dataUrl, "JPEG", 0, 0, 210, 297);
      pdf.save("Metallurgy_Report_" + getReportNo() + ".pdf");
    } catch (err) {
      console.error(
        "ERROR: " + err.message + " (" + err.name + "). Inform the user.",
      );
      alert("PDF generation failed.");
    } finally {
      restoreChartCanvas();
      if (toolbar) toolbar.style.visibility = "";
      setLoading(false);
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        buildChart();
        setTimeout(downloadPdf, 900);
      });
    });

    const btnDownload = $("btnDownload");
    const btnClose = $("btnClose");

    if (btnDownload) btnDownload.addEventListener("click", downloadPdf);
    if (btnClose)
      btnClose.addEventListener("click", function () {
        window.close();
      });
  });
})();
