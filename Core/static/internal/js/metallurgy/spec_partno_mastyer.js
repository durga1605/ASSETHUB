$(document).ready(function () {
  $("#partmastertable").DataTable();

  // EDIT - using event delegation for DataTable rows
  $("#partmastertable").on("click", ".edit-btn", function () {
    const editButton = $(this);
    $("#part_id").val($(this).data("id"));
    $("#part_no").val($(this).data("part_no"));
    $("#part_name").val($(this).data("part_name"));

    $("#surface_min").val($(this).data("surface_min"));
    $("#surface_max").val($(this).data("surface_max"));
    $("#check_surface_max").prop(
      "checked",
      $(this).data("surface_max") !== "" && $(this).data("surface_max") != null,
    );
    $("#surface_max").prop("disabled", !$("#check_surface_max").is(":checked"));
    $("#core_min").val($(this).data("core_min"));
    $("#core_max").val($(this).data("core_max"));
    $("#check_core_max").prop(
      "checked",
      $(this).data("core_max") !== "" && $(this).data("core_max") != null,
    );

    $("#core_max").prop("disabled", !$("#check_core_max").is(":checked"));
    $("#ecd_min").val($(this).data("ecd_min"));
    $("#ecd_max").val($(this).data("ecd_max"));
    $("#check_ecd_max").prop(
      "checked",
      $(this).data("ecd_max") !== "" && $(this).data("ecd_max") != null,
    );

    $("#ecd_max").prop("disabled", !$("#check_ecd_max").is(":checked"));
    setDynamicMeasurements(
      JSON.parse(editButton.attr("data-dimensional-specs") || "[]"),
    );
    const savedCutOffs = editButton.attr("data-cut-off-configuration");
    if (savedCutOffs) {
      setCutOffConfiguration(JSON.parse(savedCutOffs));
    } else {
      setCutOffConfiguration([
        {
          id: "legacy-cut-off",
          title: "Cut Off",
          value: $(this).data("cut_off") || "",
        },
      ]);
    }
    $("#surface_scale").val($(this).data("surface_scale"));
    $("#core_scale").val($(this).data("core_scale"));
    $("#ecd_scale").val($(this).data("ecd_scale"));

    $("#case_micro").val($(this).data("case_micro"));
    $("#core_micro").val($(this).data("core_micro"));

    $("#gbo").val($(this).data("gbo"));
    $("#carbide").val($(this).data("carbide"));

    // Handle checkbox selection for edit mode
    $("#check_gbo").prop(
      "checked",
      !!($(this).data("gbo") && $(this).data("gbo").trim() !== ""),
    );
    $("#check_carbide").prop(
      "checked",
      !!($(this).data("carbide") && $(this).data("carbide").trim() !== ""),
    );

    // Update hidden input for backend compatibility
    let typeVal = "";
    if ($("#check_gbo").is(":checked") && $("#check_carbide").is(":checked"))
      typeVal = "both";
    else if ($("#check_gbo").is(":checked")) typeVal = "gbo";
    else if ($("#check_carbide").is(":checked")) typeVal = "carbide";
    $("#gbo_carbide_type_hidden").val(typeVal);

    $("#customer_name").val($(this).data("customer_name"));
    $("#customer_part_no").val($(this).data("customer_part_no"));
    $("#mat_grade").val($(this).data("mat_grade"));
    setPartImagePreview($(this).attr("data-image"));
    const partEmails = this.getAttribute("data-part-emails") || "";
    if (window.partEmailsTagify) {
      const emails = partEmails
        .split(",")
        .map((email) => email.trim())
        .filter(Boolean);
      window.partEmailsTagify.removeAllTags();
      window.partEmailsTagify.addTags(emails);
      syncPartEmailsTextarea(
        window.partEmailsTagify,
        document.getElementById("part_emails"),
      );
    } else {
      $("#part_emails").val(partEmails);
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  });
  $("#check_surface_max").on("change", function () {
    $("#surface_max").prop("disabled", !this.checked);

    if (!this.checked) {
      $("#surface_max").val("");
    }
  });

  $("#check_core_max").on("change", function () {
    $("#core_max").prop("disabled", !this.checked);

    if (!this.checked) {
      $("#core_max").val("");
    }
  });

  $("#check_ecd_max").on("change", function () {
    $("#ecd_max").prop("disabled", !this.checked);

    if (!this.checked) {
      $("#ecd_max").val("");
    }
  });
  // DELETE - using event delegation for DataTable rows
  $("#partmastertable").on("click", ".delete-btn", function () {
    let id = $(this).data("id");

    Swal.fire({
      title: "Delete this part?",
      text: "This action cannot be undone.",
      icon: "warning",
      showCancelButton: true,
      confirmButtonColor: "#d33",
    }).then((result) => {
      if (result.isConfirmed) {
        window.location.href = "/core/part-master/delete/" + id + "/";
      }
    });
  });
});
document.addEventListener("DOMContentLoaded", function () {
  const cancelBtn = document.getElementById("cancelBtn");

  cancelBtn.addEventListener("click", function (event) {
    event.preventDefault();
    document.getElementById("partForm").reset();
    resetForm();
  });

  initDynamicMeasurements();
  initCutOffConfiguration();

  document.querySelectorAll(".part-image-thumbnail").forEach((image) => {
    image.addEventListener("error", function () {
      showUnavailablePartImage(this);
    });

    if (image.complete && image.naturalWidth === 0) {
      showUnavailablePartImage(image);
    }
  });

  initPartEmailsTagify();
});

const defaultMeasurementGroups = {
  pcd: "PCD",
  rcd: "RCD",
  id: "ID",
  od: "OD",
};
let generatedMeasurementId = 0;

function createMeasurementId(prefix) {
  generatedMeasurementId += 1;
  return `${prefix}-${Date.now().toString(36)}-${generatedMeasurementId.toString(36)}`;
}

function createDefaultMeasurementConfiguration() {
  return {
    schema_version: 2,
    categories: Object.entries(defaultMeasurementGroups).map(([id, title]) => ({
      id,
      title,
      min_fields: [
        { id: `${id}-min-default`, label: `${title} Min`, value: "" },
      ],
      max_fields: [
        { id: `${id}-max-default`, label: `${title} Max`, value: "" },
      ],
    })),
  };
}

function createDefaultCutOffConfiguration() {
  return [
    { id: "surface-cut-off", title: "Surface Cut Off", value: "" },
    { id: "core-cut-off", title: "Core Cut Off", value: "" },
  ];
}

function createCutOffRow(cutOff, index) {
  const row = document.createElement("tr");
  row.dataset.cutOffId = cutOff.id;

  const titleCell = document.createElement("td");
  const title = document.createElement("input");
  title.type = "text";
  title.className = "form-control form-control-sm cut-off-title";
  title.value = cutOff.title || "";
  title.required = true;
  title.setAttribute("aria-label", `Cut Off ${index + 1} title`);
  titleCell.append(title);

  const valueCell = document.createElement("td");
  const value = document.createElement("input");
  value.type = "text";
  value.className = "form-control form-control-sm cut-off-value";
  value.value = cutOff.value == null ? "" : cutOff.value;
  value.setAttribute("aria-label", `${cutOff.title || "Cut Off"} value`);
  valueCell.append(value);

  const actionCell = document.createElement("td");
  actionCell.className = "text-center";
  const removeButton = document.createElement("button");
  removeButton.type = "button";
  removeButton.className = "btn btn-sm btn-outline-danger cut-off-remove";
  removeButton.dataset.action = "remove-cut-off";
  removeButton.setAttribute(
    "aria-label",
    `Remove ${cutOff.title || "Cut Off"}`,
  );
  removeButton.textContent = "×";
  actionCell.append(removeButton);

  row.append(titleCell, valueCell, actionCell);
  return row;
}

function collectCutOffConfiguration() {
  const rows = document.querySelectorAll("#cutOffRows tr");
  return Array.from(rows, (row) => ({
    id: row.dataset.cutOffId,
    title: row.querySelector(".cut-off-title").value.trim(),
    value: row.querySelector(".cut-off-value").value,
  }));
}

function syncCutOffConfiguration() {
  const configuration = collectCutOffConfiguration();
  const hiddenInput = document.getElementById("cut_off_configuration");
  const legacyInput = document.getElementById("cut_off");
  if (hiddenInput) hiddenInput.value = JSON.stringify(configuration);
  if (legacyInput) {
    legacyInput.value = configuration.length ? configuration[0].value : "";
  }
}

function setCutOffConfiguration(savedConfiguration) {
  const container = document.getElementById("cutOffRows");
  if (!container) return;
  const configuration = Array.isArray(savedConfiguration)
    ? savedConfiguration
    : createDefaultCutOffConfiguration();
  const usedIds = new Set();
  const rows = configuration.map((cutOff, index) => {
    const entry =
      cutOff && typeof cutOff === "object"
        ? cutOff
        : { title: "", value: "" };
    let id = String(entry.id || "");
    if (!id || usedIds.has(id)) id = createMeasurementId("cut-off");
    usedIds.add(id);
    return createCutOffRow(
      {
        id,
        title: String(entry.title || ""),
        value:
          entry.value == null ? "" : String(entry.value),
      },
      index,
    );
  });
  container.replaceChildren(...rows);
  syncCutOffConfiguration();
}

function validateCutOffConfiguration() {
  const configuration = collectCutOffConfiguration();
  for (const [index, cutOff] of configuration.entries()) {
    const row = document.querySelectorAll("#cutOffRows tr")[index];
    if (!cutOff.title) {
      showMeasurementValidationError(
        "Cut Off titles cannot be empty.",
        row.querySelector(".cut-off-title"),
      );
      return false;
    }
    if (index === 0 && cutOff.value.length > 100) {
      showMeasurementValidationError(
        "The first Cut Off value must be 100 characters or fewer.",
        row.querySelector(".cut-off-value"),
      );
      return false;
    }
  }
  syncCutOffConfiguration();
  return true;
}

function initCutOffConfiguration() {
  const form = document.getElementById("partForm");
  const hiddenInput = document.getElementById("cut_off_configuration");
  const container = document.getElementById("cutOffRows");
  const addButton = document.getElementById("addCutOff");
  if (!form || !hiddenInput || !container || !addButton) return;

  let initialConfiguration;
  try {
    initialConfiguration = JSON.parse(hiddenInput.value || "null");
  } catch (error) {
    throw new TypeError("Saved Cut Off configuration could not be read.", {
      cause: error,
    });
  }
  setCutOffConfiguration(
    Array.isArray(initialConfiguration)
      ? initialConfiguration
      : createDefaultCutOffConfiguration(),
  );

  addButton.addEventListener("click", function () {
    const row = createCutOffRow(
      {
        id: createMeasurementId("cut-off"),
        title: `Cut Off ${container.children.length + 1}`,
        value: "",
      },
      container.children.length,
    );
    container.append(row);
    syncCutOffConfiguration();
    row.querySelector(".cut-off-title").focus();
  });

  container.addEventListener("click", function (event) {
    const button = event.target.closest('button[data-action="remove-cut-off"]');
    if (!button) return;
    const row = button.closest("tr");
    const value = row.querySelector(".cut-off-value").value;
    const removeRow = () => {
      row.remove();
      syncCutOffConfiguration();
    };
    if (!value) {
      removeRow();
      return;
    }
    Swal.fire({
      title: "Remove this Cut Off?",
      text: "Its value will be removed when the Part Master is saved.",
      icon: "warning",
      showCancelButton: true,
      confirmButtonColor: "#d33",
    }).then((result) => {
      if (result.isConfirmed) removeRow();
    });
  });

  form.addEventListener("submit", function (event) {
    if (!validateCutOffConfiguration()) event.preventDefault();
  });
}

function normalizeLegacyMeasurementConfiguration(saved) {
  const configuration = createDefaultMeasurementConfiguration();
  if (Array.isArray(saved)) {
    saved = { custom_measurements: saved };
  }
  if (!saved || typeof saved !== "object") return configuration;

  configuration.categories.forEach((category) => {
    const savedTitle = saved.group_titles && saved.group_titles[category.id];
    if (typeof savedTitle === "string" && savedTitle.trim()) {
      category.title = savedTitle.trim();
    }
  });
  const legacyMeasurements = Array.isArray(saved.custom_measurements)
    ? saved.custom_measurements
    : [];
  legacyMeasurements.forEach((measurement, index) => {
    if (!measurement || typeof measurement !== "object") return;
    const category = configuration.categories.find(
      (item) => item.id === measurement.group,
    );
    if (!category) return;
    const title = String(measurement.title || "").trim();
    if (!title) return;
    category.min_fields.push({
      id: `legacy-${category.id}-${index}-min`,
      label: `${title} Min`,
      value: measurement.min == null ? "" : String(measurement.min),
    });
    category.max_fields.push({
      id: `legacy-${category.id}-${index}-max`,
      label: `${title} Max`,
      value: measurement.max == null ? "" : String(measurement.max),
    });
  });
  return configuration;
}

function normalizeMeasurementConfiguration(saved) {
  if (saved && Array.isArray(saved.categories)) {
    return {
      schema_version: 2,
      categories: saved.categories,
    };
  }
  return normalizeLegacyMeasurementConfiguration(saved);
}

function createMeasurementField(category, side, field, index) {
  const fieldElement = document.createElement("div");
  fieldElement.className = "measurement-field";
  fieldElement.dataset.fieldId = field.id;
  fieldElement.dataset.side = side;

  const heading = document.createElement("div");
  heading.className = "d-flex align-items-center gap-2 mb-2";

  const label = document.createElement("input");
  label.type = "text";
  label.className = "form-control measurement-field-label";
  label.value = field.label || "";
  label.setAttribute(
    "aria-label",
    `${category.title} ${side.toUpperCase()} field title`,
  );
  heading.append(label);

  const addButton = document.createElement("button");
  addButton.type = "button";
  addButton.className = "measurement-add-btn";
  addButton.dataset.action = "add-field";
  addButton.setAttribute("aria-label", `Add ${side.toUpperCase()} field to ${category.title}`);
  addButton.textContent = "+";
  heading.append(addButton);

  if (index > 0) {
    const removeButton = document.createElement("button");
    removeButton.type = "button";
    removeButton.className = "btn btn-sm btn-outline-danger";
    removeButton.dataset.action = "remove-field";
    removeButton.textContent = "×";
    removeButton.setAttribute("aria-label", `Remove ${label.value}`);
    heading.append(removeButton);
  }

  const input = document.createElement("input");
  input.type = "number";
  input.step = "any";
  input.className = "form-control measurement-field-value";
  input.value = field.value == null ? "" : field.value;
  input.placeholder = "Enter value";
  input.setAttribute("aria-label", `${label.value} value`);
  if (
    index === 0 &&
    Object.prototype.hasOwnProperty.call(defaultMeasurementGroups, category.id)
  ) {
    input.id = `${category.id}_${side}`;
    input.name = `${category.id}_${side}`;
  }

  fieldElement.append(heading, input);
  return fieldElement;
}

function createMeasurementCategory(category) {
  const categoryElement = document.createElement("section");
  categoryElement.className = "measurement-category";
  categoryElement.dataset.categoryId = category.id;

  const header = document.createElement("div");
  header.className =
    "measurement-category-header d-flex align-items-center gap-2";

  const title = document.createElement("input");
  title.type = "text";
  title.className = "form-control measurement-category-title";
  title.value = category.title || "";
  title.required = true;
  title.setAttribute("aria-label", `${category.title || "Measurement"} category title`);
  header.append(title);

  if (!Object.prototype.hasOwnProperty.call(defaultMeasurementGroups, category.id)) {
    const removeCategory = document.createElement("button");
    removeCategory.type = "button";
    removeCategory.className = "btn btn-sm btn-outline-danger";
    removeCategory.dataset.action = "remove-category";
    removeCategory.textContent = "×";
    removeCategory.setAttribute(
      "aria-label",
      `Remove ${category.title || "measurement"} category`,
    );
    header.append(removeCategory);
  }
  categoryElement.append(header);

  const fields = document.createElement("div");
  fields.className = "row g-3";
  ["min", "max"].forEach((side) => {
    const sideColumn = document.createElement("div");
    sideColumn.className = "col-12 col-md-6";
    const sideContainer = document.createElement("div");
    sideContainer.className = "measurement-side-fields";
    sideContainer.dataset.side = side;
    const measurements = category[`${side}_fields`];
    measurements.forEach((field, index) => {
      sideContainer.append(createMeasurementField(category, side, field, index));
    });
    sideColumn.append(sideContainer);
    fields.append(sideColumn);
  });
  categoryElement.append(fields);
  return categoryElement;
}

function collectMeasurementConfiguration() {
  const categories = Array.from(
    document.querySelectorAll(".measurement-category"),
    (categoryElement) => {
      const categoryId = categoryElement.dataset.categoryId;
      const category = {
        id: categoryId,
        title: categoryElement.querySelector(".measurement-category-title").value.trim(),
        min_fields: [],
        max_fields: [],
      };
      categoryElement.querySelectorAll(".measurement-field").forEach((field) => {
        const side = field.dataset.side;
        category[`${side}_fields`].push({
          id: field.dataset.fieldId,
          label: field.querySelector(".measurement-field-label").value.trim(),
          value: field.querySelector(".measurement-field-value").value,
        });
      });
      return category;
    },
  );
  return { schema_version: 2, categories };
}

function setDynamicMeasurements(measurements) {
  const container = document.getElementById("measurementCategories");
  const configuration = normalizeMeasurementConfiguration(measurements);
  if (!container || !Array.isArray(configuration.categories)) {
    throw new TypeError("Saved measurement configuration is invalid.");
  }
  container.replaceChildren(
    ...configuration.categories.map(createMeasurementCategory),
  );
  const hiddenInput = document.getElementById("dynamic_measurements");
  if (hiddenInput) hiddenInput.value = JSON.stringify(configuration);
}

function showMeasurementValidationError(message, element) {
  Swal.fire({
    icon: "error",
    title: "Validation Error",
    text: message,
  });
  if (element) element.focus();
}

function validateDynamicMeasurements() {
  const configuration = collectMeasurementConfiguration();
  const categoryIds = new Set();
  const categoryTitles = new Set();
  const fieldIds = new Set();
  const presentDefaults = new Set();

  for (const category of configuration.categories) {
    const categoryElement = document.querySelector(
      `.measurement-category[data-category-id="${category.id}"]`,
    );
    if (!category.title) {
      showMeasurementValidationError("Category titles cannot be empty.", categoryElement.querySelector(".measurement-category-title"));
      return false;
    }
    if (categoryIds.has(category.id)) {
      showMeasurementValidationError("Measurement category IDs must be unique.");
      return false;
    }
    categoryIds.add(category.id);
    if (Object.prototype.hasOwnProperty.call(defaultMeasurementGroups, category.id)) {
      presentDefaults.add(category.id);
    } else if (!category.id.startsWith("custom-")) {
      showMeasurementValidationError("A measurement category has an invalid ID.");
      return false;
    }
    const normalizedTitle = category.title.toLocaleLowerCase();
    if (categoryTitles.has(normalizedTitle)) {
      showMeasurementValidationError(`Category title "${category.title}" is already used.`);
      return false;
    }
    categoryTitles.add(normalizedTitle);

    for (const side of ["min", "max"]) {
      const fields = category[`${side}_fields`];
      if (!fields.length) {
        showMeasurementValidationError(`${category.title} needs at least one ${side.toUpperCase()} field.`);
        return false;
      }
      for (const field of fields) {
        if (!field.label) {
          const fieldElement = categoryElement.querySelector(
            `.measurement-field[data-field-id="${field.id}"] .measurement-field-label`,
          );
          showMeasurementValidationError(
            `${category.title} ${side.toUpperCase()} field titles cannot be empty.`,
            fieldElement,
          );
          return false;
        }
        if (!fieldIds.has(field.id)) {
          fieldIds.add(field.id);
        } else {
          showMeasurementValidationError("Measurement field IDs must be unique.");
          return false;
        }
        const fieldElement = categoryElement.querySelector(
          `.measurement-field[data-field-id="${field.id}"]`,
        );
        const valueInput = fieldElement.querySelector(".measurement-field-value");
        if (!valueInput.checkValidity()) {
          showMeasurementValidationError(
            `${field.label} must be a valid number.`,
            valueInput,
          );
          return false;
        }
      }
    }

    const pairCount = Math.max(
      category.min_fields.length,
      category.max_fields.length,
    );
    for (let fieldIndex = 0; fieldIndex < pairCount; fieldIndex += 1) {
      const minField = category.min_fields[fieldIndex];
      const maxField = category.max_fields[fieldIndex];
      if (
        minField &&
        maxField &&
        minField.value !== "" &&
        maxField.value !== "" &&
        Number(minField.value) > Number(maxField.value)
      ) {
        const minInput = categoryElement.querySelector(
          `.measurement-field[data-field-id="${minField.id}"] .measurement-field-value`,
        );
        showMeasurementValidationError(
          `${category.title} Min cannot be greater than Max.`,
          minInput,
        );
        return false;
      }
    }
  }

  if (Object.keys(defaultMeasurementGroups).some((id) => !presentDefaults.has(id))) {
    showMeasurementValidationError("The PCD, RCD, ID and OD categories cannot be removed.");
    return false;
  }
  document.getElementById("dynamic_measurements").value =
    JSON.stringify(configuration);
  return true;
}

function initDynamicMeasurements() {
  const form = document.getElementById("partForm");
  const hiddenInput = document.getElementById("dynamic_measurements");
  const container = document.getElementById("measurementCategories");
  const addCategoryButton = document.getElementById("addMeasurementCategory");
  if (!form || !hiddenInput || !container || !addCategoryButton) return;

  let initialConfiguration;
  try {
    initialConfiguration = JSON.parse(hiddenInput.value || "{}");
  } catch (error) {
    throw new TypeError("Saved measurement configuration could not be read.", {
      cause: error,
    });
  }
  setDynamicMeasurements(initialConfiguration);

  addCategoryButton.addEventListener("click", function () {
    const existingTitles = new Set(
      Array.from(
        container.querySelectorAll(".measurement-category-title"),
        (input) => input.value.trim().toLocaleLowerCase(),
      ),
    );
    let categoryNumber = 1;
    while (
      existingTitles.has(`custom measurement ${categoryNumber}`.toLocaleLowerCase())
    ) {
      categoryNumber += 1;
    }
    const categoryId = createMeasurementId("custom");
    const title = `Custom Measurement ${categoryNumber}`;
    const customCategory = {
      id: categoryId,
      title,
      min_fields: [
        {
          id: createMeasurementId(`${categoryId}-min`),
          label: `${title} Min`,
          value: "",
        },
      ],
      max_fields: [
        {
          id: createMeasurementId(`${categoryId}-max`),
          label: `${title} Max`,
          value: "",
        },
      ],
    };
    container.append(createMeasurementCategory(customCategory));
    container.lastElementChild.querySelector(".measurement-category-title").focus();
  });

  container.addEventListener("click", function (event) {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    const categoryElement = button.closest(".measurement-category");
    const categoryId = categoryElement.dataset.categoryId;

    if (button.dataset.action === "add-field") {
      const side = button.closest(".measurement-field").dataset.side;
      const sideFields = Array.from(
        categoryElement.querySelectorAll(`.measurement-field[data-side="${side}"]`),
      );
      const categoryTitle = categoryElement.querySelector(
        ".measurement-category-title",
      ).value.trim();
      const field = {
        id: createMeasurementId(`${categoryId}-${side}`),
        label: `${categoryTitle} ${side.toUpperCase()} ${sideFields.length + 1}`,
        value: "",
      };
      const category = {
        id: categoryId,
        title: categoryTitle,
      };
      const newField = createMeasurementField(category, side, field, sideFields.length);
      categoryElement
        .querySelector(`.measurement-side-fields[data-side="${side}"]`)
        .append(newField);
      newField.querySelector(".measurement-field-label").focus();
      return;
    }

    if (button.dataset.action === "remove-field") {
      const fieldElement = button.closest(".measurement-field");
      const value = fieldElement.querySelector(".measurement-field-value").value;
      if (!value) {
        fieldElement.remove();
        return;
      }
      Swal.fire({
        title: "Remove this measurement field?",
        text: "Its entered value will be removed when the Part Master is saved.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#d33",
      }).then((result) => {
        if (result.isConfirmed) fieldElement.remove();
      });
      return;
    }

    if (button.dataset.action === "remove-category") {
      const hasValues = Array.from(
        categoryElement.querySelectorAll(".measurement-field-value"),
      ).some((input) => input.value !== "");
      if (!hasValues) {
        categoryElement.remove();
        return;
      }
      Swal.fire({
        title: "Remove this category?",
        text: "Its entered measurement data will be removed when the Part Master is saved.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#d33",
      }).then((result) => {
        if (result.isConfirmed) categoryElement.remove();
      });
    }
  });

  form.addEventListener("submit", function (event) {
    if (!validateDynamicMeasurements()) {
      event.preventDefault();
    }
  });
}

function showUnavailablePartImage(image) {
  image.classList.add("d-none");
  const placeholder = image.nextElementSibling;
  if (placeholder) {
    placeholder.classList.remove("d-none");
  }
}

function setPartImagePreview(src) {
  const preview = document.getElementById("imagePreview");
  const fallback = document.getElementById("imagePreviewFallback");
  if (!preview || !fallback) return;

  preview.classList.add("d-none");
  fallback.classList.add("d-none");
  preview.onload = null;
  preview.onerror = null;

  if (!src) {
    preview.removeAttribute("src");
    return;
  }

  preview.onload = function () {
    preview.classList.remove("d-none");
  };
  preview.onerror = function () {
    preview.classList.add("d-none");
    fallback.classList.remove("d-none");
  };
  preview.src = src;

  if (preview.complete) {
    if (preview.naturalWidth > 0) {
      preview.classList.remove("d-none");
    } else {
      preview.classList.add("d-none");
      fallback.classList.remove("d-none");
    }
  }
}

function getPartEmailValues(tags) {
  if (!Array.isArray(tags)) return [];

  return tags
    .map((tag) =>
      tag && typeof tag.value === "string" ? tag.value.trim() : "",
    )
    .filter(Boolean);
}

const PART_EMAIL_PATTERN = /^[a-zA-Z0-9._%+-]+@lgb\.co\.in$/;

function syncPartEmailsTextarea(tagifyInstance, textareaElement) {
  if (!textareaElement) return [];

  const emails = tagifyInstance
    ? getPartEmailValues(tagifyInstance.value)
    : textareaElement.value
        .split(/[,;\r\n]+/)
        .map((email) => email.trim())
        .filter(Boolean);

  textareaElement.value = emails.join(", ");
  return emails;
}

function validatePartEmails(tagifyInstance, textareaElement) {
  const emails = syncPartEmailsTextarea(tagifyInstance, textareaElement);
  const input =
    tagifyInstance && tagifyInstance.DOM
      ? tagifyInstance.DOM.input
      : textareaElement;

  if (!emails.length) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Email is required.",
    });
    if (input) input.focus();
    return false;
  }

  if (emails.some((email) => !PART_EMAIL_PATTERN.test(email))) {
    Swal.fire({
      icon: "error",
      title: "Invalid Email",
      text: "Only @lgb.co.in email addresses are allowed!",
    });
    if (input) input.focus();
    return false;
  }

  return true;
}

function initPartEmailsTagify() {
  const input = document.getElementById("part_emails");
  if (!input || window.partEmailsTagify) return;

  const form = document.getElementById("partForm");
  let tagifyInstance = null;
  if (form) {
    form.addEventListener("submit", function (event) {
      if (!validatePartEmails(tagifyInstance || window.partEmailsTagify, input)) {
        event.preventDefault();
      }
    });
  }

  tagifyInstance = new Tagify(input, {
    pattern: /^[a-zA-Z0-9._%+-]+@lgb\.co\.in$/,
    originalInputValueFormat: (tags) =>
      getPartEmailValues(tags).join(", "),
    dropdown: {
      enabled: 0,
    },
  });

  tagifyInstance.on("invalid", function () {
    Swal.fire({
      icon: "error",
      title: "Invalid Email",
      text: "Only @lgb.co.in email addresses are allowed!",
    });
  });

  window.partEmailsTagify = tagifyInstance;
  const syncTextarea = () =>
    syncPartEmailsTextarea(tagifyInstance, input);
  ["add", "remove", "change"].forEach((eventName) => {
    tagifyInstance.on(eventName, syncTextarea);
  });
  syncTextarea();
}
function resetForm() {
  $("#part_id").val("");
  setPartImagePreview("");
  $("#check_gbo, #check_carbide").prop("checked", false);
  $("#gbo_carbide_type_hidden").val("");
  $("#gbo, #carbide").prop("disabled", true);
  $("#check_surface_max").prop("checked", false);
  $("#check_core_max").prop("checked", false);
  $("#check_ecd_max").prop("checked", false);
  $("#surface_max").prop("disabled", true).val("");
  $("#core_max").prop("disabled", true).val("");
  $("#ecd_max").prop("disabled", true).val("");
  setDynamicMeasurements(createDefaultMeasurementConfiguration());
  setCutOffConfiguration(createDefaultCutOffConfiguration());
  if (window.partEmailsTagify) {
    window.partEmailsTagify.removeAllTags();
  } else {
    $("#part_emails").val("");
  }
}

// Checkbox selection updates hidden input and enables/disables inputs for backend compatibility
$('input[name="is_gbo"], input[name="is_carbide"]').on("change", function () {
  let typeVal = "";
  let gbo = $("#check_gbo").is(":checked");
  let carbide = $("#check_carbide").is(":checked");

  // Enable/Disable inputs based on checkbox state
  $("#gbo").prop("disabled", !gbo);
  $("#carbide").prop("disabled", !carbide);

  if (gbo && carbide) typeVal = "both";
  else if (gbo) typeVal = "gbo";
  else if (carbide) typeVal = "carbide";

  $("#gbo_carbide_type_hidden").val(typeVal);
});

$("#saveBtn").click(function () {
  if (!validateDynamicMeasurements()) {
    return;
  }

  if (
    !validatePartEmails(
      window.partEmailsTagify,
      document.getElementById("part_emails"),
    )
  ) {
    return;
  }

  var partId = $("#part_id").val();
  var partNo = $("#part_no").val();
  var partName = $("#part_name").val();

  if (!partNo || !partName) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Please fill in Part No and Part Name",
    });
    return;
  }

  var surfaceMin = parseFloat($("#surface_min").val());
  var surfaceMax = parseFloat($("#surface_max").val());
  var coreMin = parseFloat($("#core_min").val());
  var coreMax = parseFloat($("#core_max").val());
  var ecdMin = parseFloat($("#ecd_min").val());
  var ecdMax = parseFloat($("#ecd_max").val());

  if (!isNaN(surfaceMin) && !isNaN(surfaceMax) && surfaceMin > surfaceMax) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Surface Min cannot be greater than Surface Max",
    });
    return;
  }

  if (!isNaN(coreMin) && !isNaN(coreMax) && coreMin > coreMax) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Core Min cannot be greater than Core Max",
    });
    return;
  }

  if (!isNaN(ecdMin) && !isNaN(ecdMax) && ecdMin > ecdMax) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "ECD Min cannot be greater than ECD Max",
    });
    return;
  }

  for (const dimension of ["pcd", "rcd", "id", "od"]) {
    var dimensionMin = parseFloat($(`#${dimension}_min`).val());
    var dimensionMax = parseFloat($(`#${dimension}_max`).val());

    if (
      !isNaN(dimensionMin) &&
      !isNaN(dimensionMax) &&
      dimensionMin > dimensionMax
    ) {
      var dimensionLabel = dimension.toUpperCase();
      Swal.fire({
        icon: "error",
        title: "Validation Error",
        text: `${dimensionLabel} Min cannot be greater than ${dimensionLabel} Max`,
      });
      return;
    }
  }

  var isEdit = partId && partId.trim() !== "";
  var confirmTitle = isEdit ? "Update this part?" : "Save this new part?";
  var confirmText = isEdit
    ? "The existing part details will be updated."
    : "A new part will be added to the master.";

  Swal.fire({
    title: confirmTitle,
    text: confirmText,
    icon: "question",
    showCancelButton: true,
    confirmButtonText: "Yes, save it!",
    cancelButtonText: "Cancel",
  }).then((result) => {
    if (result.isConfirmed) {
      $("#partForm").submit();
    }
  });
});

document.getElementById("image").addEventListener("change", function () {
  const file = this.files[0];

  if (!file) {
    setPartImagePreview("");
    return;
  }

  const reader = new FileReader();

  reader.onload = function (e) {
    setPartImagePreview(e.target.result);
  };

  reader.readAsDataURL(file);
});
