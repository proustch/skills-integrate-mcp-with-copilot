document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const signupForm = document.getElementById("signup-form");
  const signupButton = signupForm.querySelector('button[type="submit"]');
  const messageDiv = document.getElementById("message");
  const categoryFilter = document.getElementById("category-filter");
  const activitySearch = document.getElementById("activity-search");
  const organizerLoginForm = document.getElementById("organizer-login-form");
  const organizerTokenInput = document.getElementById("organizer-token");
  const organizerMessage = document.getElementById("organizer-message");
  const organizerWorkbench = document.getElementById("organizer-workbench");
  const organizerActivityForm = document.getElementById("organizer-activity-form");
  const organizerActivities = document.getElementById("organizer-activities");
  const pendingApplications = document.getElementById("pending-applications");
  const applicationStatus = document.getElementById("application-status");
  const organizerTokenKey = "mergington-organizer-token";

  let allActivities = {};
  let organizerToken = "";

  function updateSignupButton() {
    const activity = allActivities[activitySelect.value];
    const isFull = activity
      && activity.participants.length >= activity.max_participants;
    signupButton.textContent = isFull ? "Join Waitlist" : "Sign Up";
  }

  function showMessage(element, text, kind) {
    element.textContent = text;
    element.className = kind;
    if (kind === "hidden") return;
    window.setTimeout(() => element.classList.add("hidden"), 5000);
  }

  function appendText(parent, tag, text, className = "") {
    const element = document.createElement(tag);
    element.textContent = text;
    if (className) element.className = className;
    parent.appendChild(element);
    return element;
  }

  function metadataText(details) {
    const fields = [
      `Category: ${details.category}`,
      details.subcategory ? `Subcategory: ${details.subcategory}` : "",
      details.min_age !== null && details.min_age !== undefined
        ? `Ages: ${details.min_age}${details.max_age !== null && details.max_age !== undefined ? `-${details.max_age}` : "+"}`
        : "",
      details.location ? `Location: ${details.location}` : "",
      details.price !== null && details.price !== undefined
        ? `Price: $${Number(details.price).toFixed(2)}`
        : "Free",
      details.learning_format ? `Format: ${details.learning_format}` : "",
    ].filter(Boolean);
    return fields.join(" · ");
  }

  function renderActivities() {
    activitiesList.replaceChildren();
    activitySelect.replaceChildren(new Option("-- Select an activity --", ""));
    const searchTerm = activitySearch.value.trim().toLowerCase();
    const selectedCategory = categoryFilter.value;

    Object.entries(allActivities)
      .filter(([name, details]) => {
        const matchesSearch = `${name} ${details.description}`
          .toLowerCase()
          .includes(searchTerm);
        return matchesSearch && (!selectedCategory || details.category === selectedCategory);
      })
      .forEach(([name, details]) => {
        const card = document.createElement("article");
        card.className = "activity-card";
        appendText(card, "h4", name);
        appendText(card, "p", details.description);
        appendText(card, "p", `Schedule: ${details.schedule}`);
        appendText(
          card,
          "p",
          `Availability: ${Math.max(0, details.max_participants - details.participants.length)} spots left`,
        );
        if (details.waitlist_count > 0) {
          appendText(card, "p", `Waitlist: ${details.waitlist_count} student(s)`);
        }
        appendText(card, "p", metadataText(details), "activity-metadata");

        const participantsContainer = document.createElement("div");
        participantsContainer.className = "participants-container";
        if (details.participants.length) {
          const participantsSection = document.createElement("div");
          participantsSection.className = "participants-section";
          appendText(participantsSection, "h5", "Participants:");
          const participantsList = document.createElement("ul");
          details.participants.forEach((email) => {
            const item = document.createElement("li");
            appendText(item, "span", email, "participant-email");
            if (organizerToken) {
              const removeButton = document.createElement("button");
              removeButton.type = "button";
              removeButton.className = "delete-btn";
              removeButton.textContent = "Unregister";
              removeButton.dataset.activity = name;
              removeButton.dataset.email = email;
              removeButton.addEventListener("click", handleUnregister);
              item.appendChild(removeButton);
            }
            participantsList.appendChild(item);
          });
          participantsSection.appendChild(participantsList);
          participantsContainer.appendChild(participantsSection);
        } else {
          appendText(participantsContainer, "p", "No participants yet");
        }
        card.appendChild(participantsContainer);
        activitiesList.appendChild(card);

        activitySelect.add(new Option(name, name));
      });

    updateSignupButton();
    if (!activitiesList.childElementCount) {
      appendText(activitiesList, "p", "No activities match your search.");
    }
  }

  async function fetchCategories() {
    try {
      const response = await fetch("/categories");
      if (!response.ok) throw new Error("Unable to load activity categories");
      const categories = await response.json();
      const selected = categoryFilter.value;
      categoryFilter.replaceChildren(new Option("All categories", ""));
      categories.forEach((category) => categoryFilter.add(new Option(category, category)));
      categoryFilter.value = categories.includes(selected) ? selected : "";
    } catch (error) {
      console.error("Error fetching categories:", error);
    }
  }

  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      if (!response.ok) throw new Error("Unable to load activities");
      allActivities = await response.json();
      renderActivities();
    } catch (error) {
      activitiesList.replaceChildren();
      appendText(activitiesList, "p", "Failed to load activities. Please try again later.");
      console.error("Error fetching activities:", error);
    }
  }

  async function organizerFetch(path, options = {}) {
    return fetch(path, {
      ...options,
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        "X-Organizer-Token": organizerToken,
        ...options.headers,
      },
    });
  }

  async function readResponse(response) {
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.detail || "The request failed");
    }
    return result;
  }

  async function unlockOrganizerTools(token) {
    organizerToken = token;
    const [activityResponse, applicationResponse] = await Promise.all([
      organizerFetch("/organizer/activities"),
      organizerFetch("/organizer/applications?status=pending"),
    ]);
    const [activities, applications] = await Promise.all([
      readResponse(activityResponse),
      readResponse(applicationResponse),
    ]);
    sessionStorage.setItem(organizerTokenKey, token);
    organizerWorkbench.classList.remove("hidden");
    document.getElementById("organizer-logout").classList.remove("hidden");
    organizerTokenInput.value = token;
    showMessage(organizerMessage, "Organizer tools unlocked.", "success");
    renderOrganizerActivities(activities);
    renderApplications(applications);
    renderActivities();
  }

  function lockOrganizerTools() {
    organizerToken = "";
    sessionStorage.removeItem(organizerTokenKey);
    organizerWorkbench.classList.add("hidden");
    document.getElementById("organizer-logout").classList.add("hidden");
    organizerTokenInput.value = "";
    organizerActivities.replaceChildren();
    pendingApplications.replaceChildren();
    showMessage(organizerMessage, "Organizer tools locked.", "hidden");
    renderActivities();
  }

  function renderOrganizerActivities(activities) {
    organizerActivities.replaceChildren();
    if (!activities.length) {
      appendText(organizerActivities, "p", "No activities have been created.");
      return;
    }
    activities.forEach((activity) => {
      const entry = document.createElement("article");
      entry.className = "organizer-entry";
      appendText(entry, "strong", activity.name);
      appendText(entry, "p", `Status: ${activity.status}`);
      appendText(entry, "p", metadataText(activity));
      const actions = document.createElement("div");
      actions.className = "organizer-actions";

      const editButton = document.createElement("button");
      editButton.type = "button";
      editButton.textContent = "Edit";
      editButton.addEventListener("click", () => populateActivityForm(activity));
      actions.appendChild(editButton);

      const statusSelect = document.createElement("select");
      statusSelect.setAttribute("aria-label", `Publication status for ${activity.name}`);
      ["draft", "published", "archived"].forEach((status) => {
        statusSelect.add(new Option(status, status));
      });
      statusSelect.value = activity.status;
      actions.appendChild(statusSelect);

      const statusButton = document.createElement("button");
      statusButton.type = "button";
      statusButton.textContent = "Update status";
      statusButton.addEventListener("click", async () => {
        try {
          const response = await organizerFetch(
            `/organizer/activities/${encodeURIComponent(activity.name)}/status?status=${encodeURIComponent(statusSelect.value)}`,
            { method: "PATCH" },
          );
          await readResponse(response);
          await refreshOrganizerData();
          await fetchActivities();
          showMessage(organizerMessage, "Activity status updated.", "success");
        } catch (error) {
          showMessage(organizerMessage, error.message, "error");
        }
      });
      actions.appendChild(statusButton);
      entry.appendChild(actions);
      organizerActivities.appendChild(entry);
    });
  }

  function renderApplications(applications) {
    pendingApplications.replaceChildren();
    if (!applications.length) {
      appendText(pendingApplications, "p", "There are no pending applications.");
      return;
    }
    applications.forEach((application) => {
      const entry = document.createElement("article");
      entry.className = "application-entry";
      appendText(entry, "strong", application.activity_name);
      appendText(entry, "p", `Student: ${application.email}`);
      appendText(entry, "p", `Submitted: ${application.created_at}`);
      const actions = document.createElement("div");
      actions.className = "organizer-actions";

      ["approved", "rejected"].forEach((status) => {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = status === "approved" ? "Approve" : "Reject";
        button.addEventListener("click", async () => {
          try {
            const response = await organizerFetch(
              `/organizer/applications/${application.id}`,
              { method: "PATCH", body: JSON.stringify({ status }) },
            );
            await readResponse(response);
            await refreshOrganizerData();
            await fetchActivities();
            showMessage(organizerMessage, `Application ${status}.`, "success");
          } catch (error) {
            showMessage(organizerMessage, error.message, "error");
          }
        });
        actions.appendChild(button);
      });
      entry.appendChild(actions);
      pendingApplications.appendChild(entry);
    });
  }

  async function refreshOrganizerData() {
    const [activityResponse, applicationResponse] = await Promise.all([
      organizerFetch("/organizer/activities"),
      organizerFetch("/organizer/applications?status=pending"),
    ]);
    const [activities, applications] = await Promise.all([
      readResponse(activityResponse),
      readResponse(applicationResponse),
    ]);
    renderOrganizerActivities(activities);
    renderApplications(applications);
  }

  function populateActivityForm(activity) {
    document.getElementById("editing-activity-name").value = activity.name;
    document.getElementById("organizer-name").value = activity.name;
    document.getElementById("organizer-name").disabled = true;
    document.getElementById("organizer-description").value = activity.description;
    document.getElementById("organizer-schedule").value = activity.schedule;
    document.getElementById("organizer-capacity").value = activity.max_participants;
    document.getElementById("organizer-category").value = activity.category;
    document.getElementById("organizer-subcategory").value = activity.subcategory || "";
    document.getElementById("organizer-min-age").value = activity.min_age ?? "";
    document.getElementById("organizer-max-age").value = activity.max_age ?? "";
    document.getElementById("organizer-location").value = activity.location || "";
    document.getElementById("organizer-price").value = activity.price ?? "";
    document.getElementById("organizer-format").value = activity.learning_format || "";
    document.getElementById("organizer-activity-status").value = activity.status;
    document.getElementById("cancel-activity-edit").classList.remove("hidden");
    document.getElementById("organizer-name").focus();
  }

  function resetActivityForm() {
    organizerActivityForm.reset();
    document.getElementById("editing-activity-name").value = "";
    document.getElementById("organizer-name").disabled = false;
    document.getElementById("organizer-activity-status").value = "draft";
    document.getElementById("cancel-activity-edit").classList.add("hidden");
  }

  async function handleUnregister(event) {
    const { activity, email } = event.currentTarget.dataset;
    try {
      const response = await organizerFetch(
        `/activities/${encodeURIComponent(activity)}/unregister?email=${encodeURIComponent(email)}`,
        { method: "DELETE" },
      );
      const result = await readResponse(response);
      await fetchActivities();
      await refreshOrganizerData();
      showMessage(messageDiv, result.message, "success");
    } catch (error) {
      showMessage(messageDiv, error.message || "Failed to unregister.", "error");
    }
  }

  organizerLoginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await unlockOrganizerTools(organizerTokenInput.value);
    } catch (error) {
      organizerToken = "";
      sessionStorage.removeItem(organizerTokenKey);
      organizerWorkbench.classList.add("hidden");
      showMessage(organizerMessage, error.message, "error");
    }
  });

  document.getElementById("organizer-logout").addEventListener("click", lockOrganizerTools);
  document.getElementById("cancel-activity-edit").addEventListener("click", resetActivityForm);

  organizerActivityForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const editingName = document.getElementById("editing-activity-name").value;
    const getValue = (id) => document.getElementById(id).value.trim();
    const getOptionalNumber = (id) => {
      const value = getValue(id);
      return value === "" ? null : Number(value);
    };
    const activity = {
      name: getValue("organizer-name"),
      description: getValue("organizer-description"),
      schedule: getValue("organizer-schedule"),
      max_participants: Number(getValue("organizer-capacity")),
      category: getValue("organizer-category"),
      subcategory: getValue("organizer-subcategory") || null,
      min_age: getOptionalNumber("organizer-min-age"),
      max_age: getOptionalNumber("organizer-max-age"),
      location: getValue("organizer-location") || null,
      price: getOptionalNumber("organizer-price"),
      learning_format: getValue("organizer-format") || null,
      status: getValue("organizer-activity-status"),
    };
    try {
      const response = await organizerFetch(
        editingName
          ? `/organizer/activities/${encodeURIComponent(editingName)}`
          : "/organizer/activities",
        {
          method: editingName ? "PUT" : "POST",
          body: JSON.stringify(activity),
        },
      );
      await readResponse(response);
      resetActivityForm();
      await refreshOrganizerData();
      await fetchCategories();
      await fetchActivities();
      showMessage(organizerMessage, "Activity saved.", "success");
    } catch (error) {
      showMessage(organizerMessage, error.message, "error");
    }
  });

  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("email").value.trim();
    const activity = activitySelect.value;
    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(activity)}/signup?email=${encodeURIComponent(email)}`,
        { method: "POST" },
      );
      const result = await readResponse(response);
      showMessage(messageDiv, result.message, "success");
      signupForm.reset();
      updateSignupButton();
      await fetchActivities();
    } catch (error) {
      showMessage(messageDiv, error.message || "Failed to submit application.", "error");
    }
  });

  document.getElementById("application-status-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = document.getElementById("status-email").value.trim();
    try {
      const response = await fetch(`/applications?email=${encodeURIComponent(email)}`);
      const applications = await readResponse(response);
      applicationStatus.replaceChildren();
      if (!applications.length) {
        appendText(applicationStatus, "p", "No applications found for that email.");
        return;
      }
      applications.forEach((application) => {
        appendText(
          applicationStatus,
          "p",
          `${application.activity_name}: ${application.status}`,
          "application-status-item",
        );
      });
    } catch (error) {
      showMessage(applicationStatus, error.message, "error");
    }
  });

  activitySearch.addEventListener("input", renderActivities);
  categoryFilter.addEventListener("change", renderActivities);
  activitySelect.addEventListener("change", updateSignupButton);

  const storedToken = sessionStorage.getItem(organizerTokenKey);
  if (storedToken) {
    organizerTokenInput.value = storedToken;
    unlockOrganizerTools(storedToken).catch(() => lockOrganizerTools());
  }

  fetchCategories();
  fetchActivities();
});
