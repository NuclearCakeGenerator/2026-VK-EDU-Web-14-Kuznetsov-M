function getFieldError(field) {
    if (field.required && !field.value.trim()) {
        return "Заполните это поле.";
    }

    if (field.validity.typeMismatch) {
        return "Введите корректный адрес электронной почты.";
    }

    if (field.validity.tooShort) {
        return `Введите не менее ${field.minLength} символов.`;
    }

    if (field.validity.tooLong) {
        return `Допустимо не более ${field.maxLength} символов.`;
    }

    if (field.dataset.match && field.value !== document.getElementById(field.dataset.match).value) {
        return "Пароли не совпадают.";
    }

    if (field.hasAttribute("data-tags") && field.value.trim()) {
        const tags = field.value.split(",").map((tag) => tag.trim());

        if (tags.length > 3 || tags.includes("")) {
            return "Укажите до трёх непустых тегов через запятую.";
        }
    }

    if (field.type === "file" && field.files.length > 0) {
        const allowedTypes = field.accept.split(",");

        if (!allowedTypes.includes(field.files[0].type)) {
            return "Выберите изображение в формате PNG, JPEG или WebP.";
        }
    }

    return field.validity.valid ? "" : "Проверьте значение поля.";
}

const demoForm = document.querySelector("[data-demo-form]");
const formError = demoForm.querySelector("[data-form-error]");
const formStatus = demoForm.querySelector("[data-form-status]");
const fields = [...demoForm.querySelectorAll(".form-control")];
let submitted = false;

function validateForm() {
    let firstInvalidField = null;

    for (const field of fields) {
        const message = getFieldError(field);
        const invalid = Boolean(message);
        const feedback = document.getElementById(`${field.id}-error`);

        feedback.textContent = message;
        field.classList.toggle("is-invalid", invalid);
        field.setAttribute("aria-invalid", invalid);

        if (invalid && !firstInvalidField) {
            firstInvalidField = field;
        }
    }

    formError.hidden = !firstInvalidField;
    return firstInvalidField;
}

demoForm.noValidate = true;

demoForm.addEventListener("submit", (event) => {
    event.preventDefault();
    submitted = true;

    const firstInvalidField = validateForm();
    formStatus.textContent = "";

    if (firstInvalidField) {
        firstInvalidField.focus();
        return;
    }

    formStatus.textContent = "Поля заполнены. Отправка станет доступна после подключения сервера.";
});

demoForm.addEventListener("input", () => {
    formStatus.textContent = "";

    if (submitted) {
        validateForm();
    }
});
