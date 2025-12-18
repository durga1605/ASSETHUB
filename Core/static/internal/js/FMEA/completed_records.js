
    $(document).ready(function () {

        // YEAR NAVIGATION
        $('#prevYear').click(function () {
            let y = parseInt($('#yearFilter').val() || new Date().getFullYear());
            if (y > 2000) $('#yearFilter').val(y - 1);
        });

        $('#nextYear').click(function () {
            let y = parseInt($('#yearFilter').val() || new Date().getFullYear());
            $('#yearFilter').val(y + 1);
        });

        // INIT DATATABLE
        var table = $("#completedrecords").DataTable({
            pageLength: 10,
            ordering: true
        });

        // FILTER LOGIC
        $.fn.dataTable.ext.search.push(function (settings, data) {

            if (settings.nTable.id !== "completedrecords") return true;

            let startVal = $('#startDate').val();
            let endVal = $('#endDate').val();
            let monthVal = $('#monthFilter').val();
            let yearVal = $('#yearFilter').val();

            let reviewDateStr = data[ 2 ]; // column 3
            let review = new Date(reviewDateStr);

            if (isNaN(review)) return false;

            if (startVal) {
                let s = new Date(startVal);
                if (review < s) return false;
            }

            if (endVal) {
                let e = new Date(endVal);
                if (review > e) return false;
            }

            if (monthVal !== "") {
                if (review.getMonth() !== parseInt(monthVal)) return false;
            }

            // YEAR FILTER
            if (yearVal !== "" && yearVal !== null) {
                if (review.getFullYear() !== parseInt(yearVal))
                    return false;
            }

            return true;
        });

        // FILTER BUTTON
        $('#filterBtn').click(function () {
            table.draw();
            $("#recordCount").text("Total Records: " + table.rows({ search: 'applied' }).count());
        });

        // CLEAR BUTTON
        $('#clearBtn').click(function () {
            $('#startDate').val('');
            $('#endDate').val('');
            $('#monthFilter').val('');
            $('#yearFilter').val('');
            table.draw();
            $("#recordCount").text("Total Records: " + table.rows().count());
        });

        // INITIAL COUNT
        $("#recordCount").text("Total Records: " + table.rows().count());

    });
