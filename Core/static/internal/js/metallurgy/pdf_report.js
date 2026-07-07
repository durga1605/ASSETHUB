/* pdf_report.js – chart + A4 portrait PDF */
(function () {
  "use strict";

  const CAPTURE_SCALE = 3;
  const A4_W_PX = 2480;
  const A4_H_PX = 3508;
  const PDF_PRINT_INSET_MM = 2;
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

  function fitCanvasToSingleA4Page(sourceCanvas) {
    const scale = Math.min(
      A4_W_PX / sourceCanvas.width,
      A4_H_PX / sourceCanvas.height,
    );
    const drawW = Math.round(sourceCanvas.width * scale);
    const drawH = Math.round(sourceCanvas.height * scale);
    const out = document.createElement("canvas");
    out.width = A4_W_PX;
    out.height = A4_H_PX;
    const ctx = out.getContext("2d");
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, A4_W_PX, A4_H_PX);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(
      sourceCanvas,
      Math.round((A4_W_PX - drawW) / 2),
      0,
      drawW,
      drawH,
    );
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

  const CHART_DPI_SCALE = 4;
  const CHART_LINE_WIDTH = 2.4;
  const CHART_CUTOFF_WIDTH = 1.5;
  const CHART_AXIS_BORDER_WIDTH = 1.5;
  const CHART_GRID_WIDTH = 1;
  const CHART_TICK_WIDTH = 1.2;
  const CHART_TICK_LENGTH = 4;
  const CHART_TICK_SIZE = 8;
  const CHART_TITLE_SIZE = 9;
  const CHART_LEGEND_SIZE = 9;
  const CHART_LABEL_SIZE = 9;
  const CHART_POINT_RADIUS = 3.5;
  const CHART_POINT_BORDER_WIDTH = 1.5;
  const CHART_AXIS_FONT = "Arial, Helvetica, sans-serif";
  const CHART_DATA_COLOR = "#0040c0";
  const CHART_CUTOFF_COLOR = "#555555";
  const CHART_AXIS_COLOR = "#000000";
  const CHART_GRID_COLOR = "#888888";

  /* Distinct line + marker styles for B/W print (up to 6 series) */
  const SERIES_VISUAL = [
    {
      color: "#165ce9",
      dash: [],
      pointStyle: "circle",
      lineWidth: 1.4,
      pointRadius: 3.5,
    },
    {
      color: "#d17016",
      dash: [10, 5],
      pointStyle: "rect",
      lineWidth: 1.2,
      pointRadius: 3.5,
    },
    {
      color: "#09c058",
      dash: [3, 4],
      pointStyle: "triangle",
      lineWidth: 1.2,
      pointRadius: 4,
    },
    {
      color: "#780fe0",
      dash: [12, 4, 2, 4],
      pointStyle: "rectRot",
      lineWidth: 1.2,
      pointRadius: 3.5,
    },
    {
      color: "#d5d832",
      dash: [2, 3],
      pointStyle: "cross",
      lineWidth: 1.2,
      pointRadius: 4,
    },
    {
      color: "#006880",
      dash: [14, 3, 3, 3],
      pointStyle: "star",
      lineWidth: 1.2,
      pointRadius: 4,
    },
  ];

  function getSeriesVisual(index) {
    return SERIES_VISUAL[index % SERIES_VISUAL.length];
  }

  function createDataLabelOptions(seriesCount) {
    return {
      display: function (ctx) {
        if (ctx.datasetIndex >= seriesCount) {
          return false;
        }
        return ctx.dataset.data[ctx.dataIndex] != null;
      },
      align: function (ctx) {
        return ctx.datasetIndex % 2 === 0 ? "top" : "bottom";
      },
      anchor: "center",
      offset: function (ctx) {
        const tier = Math.floor(ctx.datasetIndex / 2);
        return 4 + tier * 4;
      },
      clamp: false,
      clip: false,
      color: function (ctx) {
        if (ctx.datasetIndex >= seriesCount) {
          return CHART_AXIS_COLOR;
        }
        return getSeriesVisual(ctx.datasetIndex).color;
      },
      backgroundColor: "rgba(255,255,255,0.9)",
      borderRadius: 2,
      padding: 2,
      font: {
        size: CHART_LABEL_SIZE,
        weight: 600,
        family: CHART_AXIS_FONT,
      },
      formatter: function (value) {
        if (value == null || isNaN(value)) {
          return "";
        }
        return Math.round(value);
      },
    };
  }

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

  function embedChartImage(canvas, chartInst, displayW, displayH) {
    if (!canvas || !chartInst) {
      return null;
    }
    chartInst.update("none");
    chartInst.resize(displayW, displayH);
    chartInst.update("none");

    const existingImg = canvas.parentElement.querySelector(
      "img.traverse-chart-img",
    );
    if (existingImg) {
      existingImg.remove();
    }

    const pngSrc = canvas.toDataURL("image/png");

    const img = document.createElement("img");
    img.className = "traverse-chart-img";
    img.alt = "Hardness Traverse";
    img.src = pngSrc;
    img._traverseCanvas = canvas;
    img.setAttribute("width", String(displayW));
    img.setAttribute("height", String(displayH));
    img.style.setProperty("display", "block", "important");
    img.style.setProperty("margin", "0 auto", "important");
    img.style.setProperty("width", displayW + "px", "important");
    img.style.setProperty("height", displayH + "px", "important");
    img.style.setProperty("max-width", "100%", "important");
    img.style.setProperty("max-height", "100%", "important");
    img.style.setProperty("object-fit", "contain", "important");
    canvas.parentElement.replaceChild(img, canvas);

    return { img: img, pngSrc: pngSrc };
  }

  function restoreChartCanvasFromImg(img) {
    if (!img || !img._traverseCanvas) {
      return;
    }
    const box = img.parentElement;
    if (box) {
      box.replaceChild(img._traverseCanvas, img);
    }
  }

  function restoreAllChartCanvases() {
    document
      .querySelectorAll("img.traverse-chart-img")
      .forEach(restoreChartCanvasFromImg);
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

  function compositeChartOnCanvas(targetCanvas, pageEl, overlayRect, pngSrc) {
    if (!pngSrc || !overlayRect.w || !overlayRect.h) {
      return Promise.resolve(targetCanvas);
    }

    const pageW = pageEl.getBoundingClientRect().width;
    const pageH = pageEl.getBoundingClientRect().height;
    const scaleX = targetCanvas.width / pageW;
    const scaleY = targetCanvas.height / pageH;
    const dx = Math.round(overlayRect.x * scaleX);
    const dy = Math.round(overlayRect.y * scaleY);
    const dw = Math.round(overlayRect.w * scaleX);
    const dh = Math.round(overlayRect.h * scaleY);

    return new Promise(function (resolve) {
      const hiRes = new Image();
      hiRes.onload = function () {
        const ctx = targetCanvas.getContext("2d");
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(dx, dy, dw, dh);
        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
        ctx.drawImage(hiRes, dx, dy, dw, dh);
        resolve(targetCanvas);
      };
      hiRes.onerror = function () {
        resolve(targetCanvas);
      };
      hiRes.src = pngSrc;
    });
  }

  function getTraverseCanvases() {
    return Array.prototype.slice.call(
      document.querySelectorAll(".chart-box canvas"),
    );
  }

  function buildChart(canvas) {
    if (!canvas || typeof Chart === "undefined") {
      return null;
    }

    const existing = canvas._traverseChartInst;
    if (existing) {
      existing.destroy();
      canvas._traverseChartInst = null;
    }

    if (window.ChartDataLabels) {
      Chart.register(ChartDataLabels);
    }

    const depths = readJson("chartDepths") || [];
    const series = readJson("chartSeries") || [];
    const cutoff = readJson("chartCutoff") || 550;
    const seriesCount = series.length;
    const yScale = computeYScale(series, cutoff);

    const datasets = series.map(function (s, i) {
      const visual = getSeriesVisual(i);
      return {
        label: s.label,
        data: s.values.map(function (v) {
          return v === "" ? null : parseFloat(v);
        }),
        borderColor: visual.color,
        backgroundColor: visual.color,
        borderDash: visual.dash.slice(),
        fill: false,
        tension: 0.35,
        borderWidth: visual.lineWidth,
        pointRadius: visual.pointRadius,
        pointHoverRadius: visual.pointRadius + 1,
        pointBorderWidth: CHART_POINT_BORDER_WIDTH,
        pointBorderColor: visual.color,
        pointBackgroundColor: visual.color,
        pointStyle: visual.pointStyle,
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
    const displayW = dims.w;
    const displayH = dims.h;

    canvas.style.setProperty("width", displayW + "px", "important");
    canvas.style.setProperty("height", displayH + "px", "important");
    canvas.width = displayW;
    canvas.height = displayH;

    const scaleFont = function (size) {
      return {
        size: size,
        weight: 500,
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

    const topPad = 26 + Math.min(seriesCount * 4, 12);

    const chartInst = new Chart(canvas, {
      type: "line",
      data: { labels: depths, datasets: datasets },
      options: {
        animation: false,
        responsive: false,
        maintainAspectRatio: false,
        devicePixelRatio: CHART_DPI_SCALE,
        backgroundColor: "#ffffff",
        layout: { padding: { top: topPad, right: 4, bottom: 4, left: 6 } },
        plugins: {
          datalabels: createDataLabelOptions(seriesCount),
          legend: {
            position: "top",
            align: "center",
            labels: {
              color: CHART_AXIS_COLOR,
              boxWidth: 28,
              boxHeight: CHART_LINE_WIDTH,
              padding: 6,
              font: scaleFont(CHART_LEGEND_SIZE),
              usePointStyle: true,
              pointStyleWidth: 12,
              generateLabels: function (chart) {
                return Chart.defaults.plugins.legend.labels
                  .generateLabels(chart)
                  .map(function (label) {
                    const ds = chart.data.datasets[label.datasetIndex];
                    if (!ds) {
                      return label;
                    }
                    if (ds.pointStyle) {
                      label.pointStyle = ds.pointStyle;
                    }
                    if (ds.borderDash && ds.borderDash.length) {
                      label.lineDash = ds.borderDash.slice();
                    }
                    label.lineWidth = ds.borderWidth || CHART_LINE_WIDTH;
                    label.strokeStyle = ds.borderColor || CHART_AXIS_COLOR;
                    label.fillStyle = ds.borderColor || CHART_AXIS_COLOR;
                    return label;
                  });
              },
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

    chartInst.resize(displayW, displayH);
    chartInst.update("none");

    canvas._traverseChartInst = chartInst;
    canvas._traverseDisplayW = displayW;
    canvas._traverseDisplayH = displayH;

    return chartInst;
  }

  function buildAllCharts() {
    return getTraverseCanvases().map(function (canvas) {
      return buildChart(canvas);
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
    page.classList.add("pdf-capture");
    setLoading(true);

    restoreAllChartCanvases();
    await new Promise(function (resolve) {
      requestAnimationFrame(function () {
        requestAnimationFrame(resolve);
      });
    });
    buildAllCharts();

    try {
      await new Promise(function (resolve) {
        setTimeout(resolve, 500);
      });

      const chartExports = [];
      getTraverseCanvases().forEach(function (canvas) {
        const chartInst = canvas._traverseChartInst;
        if (!chartInst) {
          return;
        }
        const exported = embedChartImage(
          canvas,
          chartInst,
          canvas._traverseDisplayW,
          canvas._traverseDisplayH,
        );
        if (exported) {
          chartExports.push(exported);
        }
      });

      const chartOverlays = chartExports.map(function (exp) {
        return {
          rect: getChartOverlayRect(page, exp.img),
          pngSrc: exp.pngSrc,
        };
      });

      await new Promise(function (resolve) {
        setTimeout(resolve, 300);
      });

      window.scrollTo(0, 0);
      page.scrollTop = 0;

      const rawCanvas = await html2canvas(page, {
        scale: CAPTURE_SCALE,
        useCORS: true,
        allowTaint: true,
        backgroundColor: "#ffffff",
        logging: false,
        imageTimeout: 20000,
        removeContainer: true,
        scrollX: 0,
        scrollY: 0,
        width: page.scrollWidth,
        height: page.scrollHeight,
        windowWidth: page.scrollWidth,
        windowHeight: page.scrollHeight,
      });

      let workingCanvas = rawCanvas;
      for (let i = 0; i < chartOverlays.length; i += 1) {
        const overlay = chartOverlays[i];
        if (overlay.rect && overlay.rect.w) {
          workingCanvas = await compositeChartOnCanvas(
            workingCanvas,
            page,
            overlay.rect,
            overlay.pngSrc,
          );
        }
      }

      const finalCanvas = fitCanvasToSingleA4Page(workingCanvas);
      const encoded = encodeCanvas(finalCanvas);

      const pdf = new jsPDF({
        orientation: "p",
        unit: "mm",
        format: "a4",
        compress: true,
      });
      const inset = PDF_PRINT_INSET_MM;
      const printW = 210 - inset * 2;
      const printH = 297 - inset * 2;
      pdf.addImage(encoded.dataUrl, "JPEG", inset, inset, printW, printH);
      pdf.save("Metallurgy_Report_" + getReportNo() + ".pdf");
    } catch (err) {
      console.error(
        "ERROR: " + err.message + " (" + err.name + "). Inform the user.",
      );
      alert("PDF generation failed.");
    } finally {
      page.classList.remove("pdf-capture");
      restoreAllChartCanvases();
      buildAllCharts();
      if (toolbar) toolbar.style.visibility = "";
      setLoading(false);
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        buildAllCharts();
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
