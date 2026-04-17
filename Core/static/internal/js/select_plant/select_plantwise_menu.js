    document.getElementById("plantSelect").addEventListener("change", function () {
        const plantCode = this.value;
        if (plantCode) {
            window.location.href = "?plant=" + plantCode;
        }
    });
