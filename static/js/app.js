/*
static/js/app.js
Small helpers used across StudyMate. Plain JavaScript, no frameworks.
Every check here is only for convenience: the server always validates again.
*/
document.addEventListener("DOMContentLoaded", function () {

    // ------------------------------------------------------------------
    // 1. Password show/hide buttons
    //    A button with data-password-toggle="password" switches the input
    //    with id="password" between hidden (dots) and visible text.
    // ------------------------------------------------------------------
    document.querySelectorAll("[data-password-toggle]").forEach(function (button) {
        button.addEventListener("click", function () {
            const input = document.getElementById(button.dataset.passwordToggle);
            const icon = button.querySelector("i");
            const isVisible = input.type === "text";

            input.type = isVisible ? "password" : "text";
            icon.className = isVisible ? "bi bi-eye" : "bi bi-eye-slash";
            button.setAttribute("aria-label", isVisible ? "Show password" : "Hide password");
            button.setAttribute("aria-pressed", String(!isVisible));
        });
    });

    // ------------------------------------------------------------------
    // 2. "Confirm password" must match the password
    //    An input with data-match="password" must equal the input with id="password".
    // ------------------------------------------------------------------
    document.querySelectorAll("[data-match]").forEach(function (confirmInput) {
        const originalInput = document.getElementById(confirmInput.dataset.match);

        function checkMatch() {
            const different = confirmInput.value !== "" && confirmInput.value !== originalInput.value;
            // An empty string means "valid"; any text marks the field as invalid
            confirmInput.setCustomValidity(different ? "Passwords do not match." : "");
        }

        confirmInput.addEventListener("input", checkMatch);
        originalInput.addEventListener("input", checkMatch);
    });

    // ------------------------------------------------------------------
    // 3. Instant form validation (Bootstrap style)
    //    Forms with class="needs-validation" are checked before sending.
    //    Invalid fields turn red and show the message under them.
    // ------------------------------------------------------------------
    document.querySelectorAll("form.needs-validation").forEach(function (form) {
        form.addEventListener("submit", function (event) {
            if (!form.checkValidity()) {
                event.preventDefault();     // don't send the form yet
                event.stopPropagation();
                const firstInvalid = form.querySelector(":invalid");
                if (firstInvalid) {
                    firstInvalid.focus();   // take the user to the first problem
                }
            }
            form.classList.add("was-validated");   // tells Bootstrap to show red/green styles
        });
    });

    // ------------------------------------------------------------------
    // 4. Live search for a list of cards (used on the Subjects page)
    //    <input data-filter-list="subject-grid"> filters the children of
    //    the element with id="subject-grid". Each child has a data-search
    //    attribute with the text to search in. Nothing is sent to the server.
    // ------------------------------------------------------------------
    document.querySelectorAll("[data-filter-list]").forEach(function (searchBox) {
        const listId = searchBox.dataset.filterList;
        const list = document.getElementById(listId);
        const emptyMessage = document.getElementById(listId + "-empty");

        searchBox.addEventListener("input", function () {
            const searchText = searchBox.value.trim().toLowerCase();
            let visibleCount = 0;

            list.querySelectorAll("[data-search]").forEach(function (item) {
                const matches = item.dataset.search.includes(searchText);
                item.hidden = !matches;          // hide cards that don't match
                if (matches) {
                    visibleCount++;
                }
            });

            if (emptyMessage) {
                emptyMessage.hidden = visibleCount > 0;
            }
        });
    });
});