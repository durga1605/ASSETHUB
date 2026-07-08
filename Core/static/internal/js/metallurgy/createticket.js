document.addEventListener("DOMContentLoaded", function () {
  showTicketCreatedAlert();

  flatpickr("#date", {
    dateFormat: "Y-m-d",
    allowInput: true,
    maxDate: "today",
  });

  const partSelect = document.getElementById("part_number");
  const vendorForm = document.getElementById("vendorForm");
  const vendorRadios = document.querySelectorAll("input[name='vendor_type']");
  const partSlim = new SlimSelect({
    select: "#part_number",
    settings: {
      placeholderText: "Search Part Number",
      searchPlaceholder: "Type Part Number...",
      searchText: "No Part Number Found",
      searchHighlight: true,
    },

    events: {
      afterChange: function () {
        fillPartDetails();
      },
    },
  });
  function fillPartDetails() {
    if (!partSelect) {
      return;
    }

    const selectedOption = partSelect.options[partSelect.selectedIndex];
    if (selectedOption && selectedOption.value) {
      const setVal = (id, val) => {
        const el = document.getElementById(id);
        if (el) el.value = val;
      };

      setVal("part_name", selectedOption.getAttribute("data-part_name") || "");
      setVal(
        "spec_surface_min",
        selectedOption.getAttribute("data-surface_min") || "",
      );
      setVal(
        "spec_surface_max",
        selectedOption.getAttribute("data-surface_max") || "",
      );
      setVal(
        "spec_core_min",
        selectedOption.getAttribute("data-core_min") || "",
      );
      setVal(
        "spec_core_max",
        selectedOption.getAttribute("data-core_max") || "",
      );
      setVal(
        "spec_casedepth_min",
        selectedOption.getAttribute("data-ecd_min") || "",
      );
      setVal(
        "spec_casedepth_max",
        selectedOption.getAttribute("data-ecd_max") || "",
      );
      setVal(
        "spec_surface_scale",
        selectedOption.getAttribute("data-surface_scale") || "",
      );
      setVal(
        "spec_core_scale",
        selectedOption.getAttribute("data-core_scale") || "",
      );
      setVal(
        "spec_ecd_scale",
        selectedOption.getAttribute("data-ecd_scale") || "",
      );
      setVal("cut_off", selectedOption.getAttribute("data-cut_off") || "");
      setVal(
        "microcase_spec",
        selectedOption.getAttribute("data-case_micro") || "",
      );
      setVal(
        "microcore_spec",
        selectedOption.getAttribute("data-core_micro") || "",
      );
      setVal("spec_gbo", selectedOption.getAttribute("data-gbo") || "");
      setVal("spec_carbide", selectedOption.getAttribute("data-carbide") || "");
      setVal(
        "customer_name",
        selectedOption.getAttribute("data-customer_name") || "",
      );
      setVal(
        "customer_part_no",
        selectedOption.getAttribute("data-customer_part_no") || "",
      );
      setVal(
        "material_grade",
        selectedOption.getAttribute("data-material_grade") || "",
      );

      // Handle part image
      const imageUrl = selectedOption.getAttribute("data-image") || "";
      const imageContainer = document.getElementById("partImageContainer");

      if (imageContainer) {
        if (imageUrl) {
          imageContainer.innerHTML = `
            <img src="${imageUrl}"
                 id="partImage"
                 class="img-fluid rounded border"
                 style="max-height:140px;width:100%;object-fit:contain;">
          `;
        } else {
          imageContainer.innerHTML = `
            <div class="text-muted">
              No part image available.
            </div>
          `;
        }
      }
    } else {
      const setVal = (id, val) => {
        const el = document.getElementById(id);
        if (el) el.value = val;
      };
      setVal("part_name", "");
      setVal("spec_surface_min", "");
      setVal("spec_surface_max", "");
      setVal("spec_core_min", "");
      setVal("spec_core_max", "");
      setVal("spec_casedepth_min", "");
      setVal("spec_casedepth_max", "");
      setVal("spec_surface_scale", "");
      setVal("spec_core_scale", "");
      setVal("spec_ecd_scale", "");
      setVal("cut_off", "");
      setVal("microcase_spec", "");
      setVal("microcore_spec", "");
      setVal("spec_gbo", "");
      setVal("spec_carbide", "");
      setVal("customer_name", "");
      setVal("customer_part_no", "");
      setVal("material_grade", "");

      const imageContainer = document.getElementById("partImageContainer");
      if (imageContainer) {
        imageContainer.innerHTML = `
          <div class="text-muted">
            No part image available.
          </div>
        `;
      }
    }
  }

  function toggleVendorField() {
    const vendorType = document.querySelector(
      "input[name='vendor_type']:checked",
    );
    const inhouseField = document.getElementById("inhouse_field");
    const vendorField = document.getElementById("vendor_field");
    const inhouseSelect = document.getElementById("inhouse_select");
    const vendorSelect = document.getElementById("vendor_select");

    if (
      !vendorType ||
      !inhouseField ||
      !vendorField ||
      !inhouseSelect ||
      !vendorSelect
    ) {
      return;
    }

    if (vendorType.value === "vendor") {
      inhouseField.style.display = "none";
      vendorField.style.display = "block";
      inhouseSelect.required = false;
      vendorSelect.required = true;
    } else {
      inhouseField.style.display = "block";
      vendorField.style.display = "none";
      inhouseSelect.required = true;
      vendorSelect.required = false;
    }
  }

  function syncReceivedFrom() {
    const receivedFromInput = document.getElementById("received_from");
    const vendorType = document.querySelector(
      "input[name='vendor_type']:checked",
    );
    if (!receivedFromInput) return;

    if (vendorType?.value === "vendor") {
      receivedFromInput.value =
        document.getElementById("vendor_select")?.value.trim() || "";
    } else {
      receivedFromInput.value =
        document.getElementById("inhouse_select")?.value.trim() || "";
    }
  }

  function validateVendor() {
    const vendorType = document.querySelector(
      "input[name='vendor_type']:checked",
    );
    if (!vendorType) {
      return false;
    }

    if (vendorType.value === "inhouse") {
      const inhouseSelect = document.getElementById("inhouse_select");
      if (!inhouseSelect || !inhouseSelect.value.trim()) {
        alert("Please select a Inhouse Loc");
        return false;
      }
    } else {
      const vendorSelect = document.getElementById("vendor_select");
      if (!vendorSelect || !vendorSelect.value.trim()) {
        alert("Please select a Vendor");
        return false;
      }
    }
    return true;
  }

  function validateSpecs() {
    const surfaceMin = parseFloat(
      document.getElementById("spec_surface_min").value,
    );
    const surfaceMax = parseFloat(
      document.getElementById("spec_surface_max").value,
    );
    const coreMin = parseFloat(document.getElementById("spec_core_min").value);
    const coreMax = parseFloat(document.getElementById("spec_core_max").value);
    const ecdMin = parseFloat(
      document.getElementById("spec_casedepth_min").value,
    );
    const ecdMax = parseFloat(
      document.getElementById("spec_casedepth_max").value,
    );

    if (!isNaN(surfaceMin) && !isNaN(surfaceMax) && surfaceMin > surfaceMax) {
      alert("Surface Min cannot be greater than Surface Max");
      return false;
    }
    if (!isNaN(coreMin) && !isNaN(coreMax) && coreMin > coreMax) {
      alert("Core Min cannot be greater than Core Max");
      return false;
    }
    if (!isNaN(ecdMin) && !isNaN(ecdMax) && ecdMin > ecdMax) {
      alert("ECD Min cannot be greater than ECD Max");
      return false;
    }
    return true;
  }

  if (vendorRadios.length) {
    vendorRadios.forEach((radio) => {
      radio.addEventListener("change", toggleVendorField);
    });
  }

  toggleVendorField();

  if (vendorForm) {
    vendorForm.addEventListener("submit", function (e) {
      syncReceivedFrom();

      const inhouseSelect = document.getElementById("inhouse_select");
      const vendorSelect = document.getElementById("vendor_select");
      const vendorType = document.querySelector(
        "input[name='vendor_type']:checked",
      );

      if (vendorType?.value === "inhouse") {
        if (vendorSelect) vendorSelect.disabled = true;
      } else if (inhouseSelect) {
        inhouseSelect.disabled = true;
      }

      if (!validateVendor() || !validateSpecs()) {
        e.preventDefault();
        if (inhouseSelect) inhouseSelect.disabled = false;
        if (vendorSelect) vendorSelect.disabled = false;
      }
    });
  }

  const inhouseRadio = document.getElementById("vendor_type_inhouse");
  const vendorRadio = document.getElementById("vendor_type_vendor");

  const inhouseField = document.getElementById("inhouse_field");
  const vendorField = document.getElementById("vendor_field");

  function toggleFields() {
    if (inhouseRadio.checked) {
      inhouseField.classList.remove("d-none");
      vendorField.classList.add("d-none");

      // clear vendor select
      document.getElementById("vendor_select").value = "";
    } else {
      vendorField.classList.remove("d-none");
      inhouseField.classList.add("d-none");

      // clear inhouse select
      document.getElementById("inhouse_select").value = "";
    }
  }

  // Initial load
  toggleFields();

  // On change
  inhouseRadio.addEventListener("change", toggleFields);
  vendorRadio.addEventListener("change", toggleFields);
  const stageCheckbox = document.getElementById("enable_stage_inspection");
  const stageInput = document.getElementById("inspec_stage");

  if (stageCheckbox && stageInput) {
    stageInput.disabled = true;
    stageInput.required = false;

    stageCheckbox.addEventListener("change", function () {
      if (this.checked) {
        stageInput.disabled = false;
        stageInput.required = true;
        stageInput.focus();
      } else {
        stageInput.disabled = true;
        stageInput.required = false;
        stageInput.value = "";
      }
    });
  }
});

function showTicketCreatedAlert() {
  const dataEl = document.getElementById("ticket-created-data");
  if (!dataEl || typeof Swal === "undefined") return;

  let data;
  try {
    data = JSON.parse(dataEl.textContent || "{}");
  } catch {
    return;
  }

  if (!data.reference_no) return;

  Swal.fire({
    icon: "success",
    title: "Ticket Created Successfully",
    html: `
      <p class="mb-1">Reference No: <strong>${data.reference_no}</strong></p>
      ${
        data.report_register_no
          ? `<p class="mb-0">Report No: <strong>${data.report_register_no}</strong></p>`
          : ""
      }
    `,
    confirmButtonText: "OK",
    confirmButtonColor: "#3085d6",
  });
}
