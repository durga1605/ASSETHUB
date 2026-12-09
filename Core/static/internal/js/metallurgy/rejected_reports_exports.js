(() => {
    const exportButton = document.querySelector("[data-rejected-export='pdf']");
    if (!exportButton) {
        return;
    }

    function showExportError(error) {
        console.error("Rejected Reports PDF export failed.", error);
        if (window.Swal) {
            window.Swal.fire({
                icon: "error",
                title: "Export failed",
                text: "The PDF could not be generated. Please try again.",
            });
        } else {
            window.alert("The PDF could not be generated. Please try again.");
        }
    }

    function getTableData() {
        const table = document.getElementById("rejectedReportsTable");
        if (!table || !table.tHead || !table.tBodies.length) {
            throw new Error("The rejected reports table is unavailable.");
        }

        const exportCells = (row) =>
            Array.from(row.cells)
                .filter((cell) => !cell.hasAttribute("data-export-exclude"))
                .map((cell) => cell.innerText.replace(/\s+/g, " ").trim());

        return {
            headers: exportCells(table.tHead.rows[0]),
            rows: Array.from(table.tBodies[0].rows, exportCells),
        };
    }

    function generatePdf() {
        const { jsPDF } = window.jspdf || {};
        if (!jsPDF) {
            throw new Error("The PDF library did not load.");
        }

        const { headers, rows } = getTableData();
        const document = new jsPDF({
            orientation: "landscape",
            unit: "mm",
            format: "a3",
        });
        const generatedAt = new Intl.DateTimeFormat(undefined, {
            dateStyle: "medium",
            timeStyle: "short",
        }).format(new Date());
        const margin = 12;

        document.setProperties({ title: "Metallurgy Rejected Reports" });
        document.setFontSize(16);
        document.text("Metallurgy Rejected Reports", margin, 13);
        document.setFontSize(9);
        document.text(`Generated: ${generatedAt}`, margin, 20);
        document.autoTable({
            head: [headers],
            body: rows,
            startY: 27,
            margin: { left: margin, right: margin, top: 27, bottom: 12 },
            tableWidth: "auto",
            styles: {
                fontSize: 8,
                cellPadding: 2,
                overflow: "linebreak",
                valign: "top",
            },
            headStyles: {
                fillColor: [36, 71, 107],
                textColor: [255, 255, 255],
            },
            columnStyles: {
                0: { cellWidth: 48 },
                1: { cellWidth: 34 },
                2: { cellWidth: 32 },
                3: { cellWidth: 55 },
                4: { cellWidth: 50 },
                5: { cellWidth: 45 },
                6: { cellWidth: 132 },
            },
            rowPageBreak: "avoid",
        });
        document.save("metallurgy-rejected-reports.pdf");
    }

    exportButton.addEventListener("click", () => {
        try {
            generatePdf();
        } catch (error) {
            showExportError(error);
        }
    });
})();
