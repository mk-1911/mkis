
document.addEventListener("DOMContentLoaded", () => {
    const root = document.documentElement;

    const toggle = document.getElementById("themeToggle");
    const icon = document.getElementById("themeIcon");
    const label = document.getElementById("themeLabel");

    const savedTheme = localStorage.getItem("mkis-theme") || "dark";

    function applyTheme(theme) {
        const selectedTheme = theme === "light" ? "light" : "dark";

        root.setAttribute("data-theme", selectedTheme);
        localStorage.setItem("mkis-theme", selectedTheme);

        if (selectedTheme === "dark") {
            icon.textContent = "☀";
            label.textContent = toggle.dataset.lightLabel;
        } else {
            icon.textContent = "☾";
            label.textContent = toggle.dataset.darkLabel;
        }
    }

    applyTheme(savedTheme);

    toggle.addEventListener("click", () => {
        const currentTheme = root.getAttribute("data-theme");

        applyTheme(currentTheme === "dark" ? "light" : "dark");
    });


    // SQL editor: use Tab to indent instead of leaving the editor.
    document.querySelectorAll(".sql-editor").forEach(editor => {
        editor.addEventListener("keydown", event => {
            if (event.key !== "Tab") {
                return;
            }

            event.preventDefault();

            const start = editor.selectionStart;
            const end = editor.selectionEnd;

            editor.value =
                editor.value.substring(0, start) +
                "    " +
                editor.value.substring(end);

            editor.selectionStart = start + 4;
            editor.selectionEnd = start + 4;
        });
    });


    // Prevent accidental double submission of SQL scripts.
    document.querySelectorAll(".sql-panel").forEach(form => {
        form.addEventListener("submit", () => {
            const button = form.querySelector('button[type="submit"]');

            if (!button) {
                return;
            }

            button.disabled = true;
            button.style.opacity = "0.65";
            button.style.cursor = "wait";
        });
    });
});
