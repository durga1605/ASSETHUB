$(document).ready(function () {
  if (!$.fn.DataTable.isDataTable("#completed_tray_table")) {
    const table = $("#completed_tray_table").DataTable({
      pageLength: 25,
      order: [[1, "desc"]],
    });

    // Filter Logic
    $("#applyFilter").on("click", function () {
      const startDate = $("#start_date").val();
      const endDate = $("#end_date").val();
      const trayType = $("#tray_type_filter").val();
      const status = $("#status_filter").val();

      // Clear previous custom search
      while ($.fn.dataTable.ext.search.length > 0) {
        $.fn.dataTable.ext.search.pop();
      }

      // Add custom search for date range
      if (startDate || endDate) {
        $.fn.dataTable.ext.search.push(function (settings, data, dataIndex) {
          const calDateStr = data[3]; // Calibration Date column
          if (calDateStr === "-") return false;

          const parts = calDateStr.split("/");
          const calDate = new Date(parts[2], parts[1] - 1, parts[0]);

          if (startDate && calDate < new Date(startDate)) return false;
          if (endDate && calDate > new Date(endDate)) return false;
          return true;
        });
      }

      // Apply column searches for other fields
      if (trayType) {
        table.column(1).search(trayType);
      } else {
        table.column(1).search("");
      }

      if (status) {
        table.column(5).search(status);
      } else {
        table.column(5).search("");
      }

      table.draw();
    });

    $("#clearFilter").on("click", function () {
      $("#start_date, #end_date, #tray_type_filter, #status_filter").val("");

      // Clear custom search
      while ($.fn.dataTable.ext.search.length > 0) {
        $.fn.dataTable.ext.search.pop();
      }

      table.search("").columns().search("").draw();
    });
  }
});
