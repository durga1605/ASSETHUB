document.addEventListener("DOMContentLoaded", function () {
  flatpickr("#date", {
    dateFormat: "Y-m-d",
    allowInput: true,
    maxDate: "today",
  });

  const partSelect = document.getElementById("part_number");
  const vendorForm = document.getElementById("vendorForm");
  const vendorRadios = document.querySelectorAll("input[name='vendor_type']");

  function fillPartDetails() {
    if (!partSelect) {
      return;
    }

    const selectedOption = partSelect.options[partSelect.selectedIndex];
    if (selectedOption && selectedOption.value) {
      document.getElementById("part_name").value =
        selectedOption.getAttribute("data-part_name") || "";
      document.getElementById("spec_surface_min").value =
        selectedOption.getAttribute("data-surface_min") || "";
      document.getElementById("spec_surface_max").value =
        selectedOption.getAttribute("data-surface_max") || "";
      document.getElementById("spec_core_min").value =
        selectedOption.getAttribute("data-core_min") || "";
      document.getElementById("spec_core_max").value =
        selectedOption.getAttribute("data-core_max") || "";
      document.getElementById("spec_casedepth_min").value =
        selectedOption.getAttribute("data-ecd_min") || "";
      document.getElementById("spec_casedepth_max").value =
        selectedOption.getAttribute("data-ecd_max") || "";
      document.getElementById("microcase_spec").value =
        selectedOption.getAttribute("data-case_micro") || "";
      document.getElementById("microcore_spec").value =
        selectedOption.getAttribute("data-core_micro") || "";
      document.getElementById("spec_gbo").value =
        selectedOption.getAttribute("data-gbo") || "";
      document.getElementById("spec_carbide").value =
        selectedOption.getAttribute("data-carbide") || "";
      document.getElementById("customer_name").value =
        selectedOption.dataset.customer_name || "";
      document.getElementById("customer_part_no").value =
        selectedOption.dataset.customer_part_no || "";
      document.getElementById("material_grade").value =
        selectedOption.dataset.material_grade || "";

      // Handle part image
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

      console.log(selectedOption.dataset);
    } else {
      document.getElementById("part_name").value = "";
      document.getElementById("spec_surface_min").value = "";
      document.getElementById("spec_surface_max").value = "";
      document.getElementById("spec_core_min").value = "";
      document.getElementById("spec_core_max").value = "";
      document.getElementById("spec_casedepth_min").value = "";
      document.getElementById("spec_casedepth_max").value = "";
      document.getElementById("microcase_spec").value = "";
      document.getElementById("microcore_spec").value = "";
      document.getElementById("spec_gbo").value = "";
      document.getElementById("spec_carbide").value = "";
      document.getElementById("customer_name").value = "";
      document.getElementById("customer_part_no").value = "";
      document.getElementById("material_grade").value = "";

      // Hide image and show no image message when no part selected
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
    const vendorInput = document.getElementById("vendor");
    const vendorSelect = document.getElementById("vendor_select");

    if (
      !vendorType ||
      !inhouseField ||
      !vendorField ||
      !vendorInput ||
      !vendorSelect
    ) {
      return;
    }

    if (vendorType.value === "vendor") {
      inhouseField.style.display = "none";
      vendorField.style.display = "block";
      vendorInput.required = false;
      vendorSelect.required = true;
    } else {
      inhouseField.style.display = "block";
      vendorField.style.display = "none";
      vendorInput.required = true;
      vendorSelect.required = false;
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
      const vendor = document.getElementById("vendor");
      if (vendor) {
        vendor.value = inhouseSelect.value;
      }
    } else {
      const vendorSelect = document.getElementById("vendor_select");
      if (!vendorSelect || !vendorSelect.value.trim()) {
        alert("Please select a Vendor");
        return false;
      }
      const vendor = document.getElementById("vendor");
      if (vendor) {
        vendor.value = vendorSelect.value;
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

  if (partSelect) {
    partSelect.addEventListener("change", fillPartDetails);
  }

  if (vendorRadios.length) {
    vendorRadios.forEach((radio) => {
      radio.addEventListener("change", toggleVendorField);
    });
  }

  toggleVendorField();

  if (vendorForm) {
    vendorForm.addEventListener("submit", function (e) {
      if (!validateVendor() || !validateSpecs()) {
        e.preventDefault();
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
});
