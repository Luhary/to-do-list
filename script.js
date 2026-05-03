const authSection = document.getElementById("auth-section");
const todoSection = document.getElementById("todo-section");
const message = document.getElementById("message");

const usernameInput = document.getElementById("username-input");
const passwordInput = document.getElementById("password-input");
const registerBtn = document.getElementById("register-btn");
const loginBtn = document.getElementById("login-btn");
const logoutBtn = document.getElementById("logout-btn");
const welcomeText = document.getElementById("welcome-text");

const todoForm = document.getElementById("todo-form");
const todoInput = document.getElementById("todo-input");
const deadlineInput = document.getElementById("deadline-input");
const todoList = document.getElementById("todo-list");

function setMessage(text, isError = false) {
  message.textContent = text;
  message.style.color = isError ? "#b91c1c" : "#374151";
}

function formatDeadline(deadline) {
  if (!deadline) return "Без дедлайна";
  const date = new Date(deadline);
  if (Number.isNaN(date.getTime())) return "Без дедлайна";
  return date.toLocaleString("ru-RU");
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || "Ошибка запроса");
  }
  return data;
}

function setAuthState(user) {
  const isAuth = Boolean(user);
  authSection.classList.toggle("hidden", isAuth);
  todoSection.classList.toggle("hidden", !isAuth);
  if (isAuth) {
    welcomeText.textContent = `Привет, ${user.username}!`;
  }
}

function createTodoElement(todo) {
  const item = document.createElement("li");
  item.className = "todo-item";
  item.classList.toggle("completed", todo.completed);

  const label = document.createElement("label");
  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.checked = todo.completed;

  const textWrap = document.createElement("div");
  const text = document.createElement("span");
  text.className = "todo-text";
  text.textContent = todo.text;
  const deadline = document.createElement("small");
  deadline.className = "todo-deadline";
  deadline.textContent = `Дедлайн: ${formatDeadline(todo.deadline)}`;
  textWrap.append(text, deadline);

  checkbox.addEventListener("change", async () => {
    try {
      await api(`/api/todos/${todo.id}`, {
        method: "PATCH",
        body: JSON.stringify({ completed: checkbox.checked })
      });
      item.classList.toggle("completed", checkbox.checked);
    } catch (error) {
      checkbox.checked = !checkbox.checked;
      setMessage(error.message, true);
    }
  });

  const deleteButton = document.createElement("button");
  deleteButton.type = "button";
  deleteButton.className = "delete-btn";
  deleteButton.textContent = "Удалить";
  deleteButton.addEventListener("click", async () => {
    try {
      await api(`/api/todos/${todo.id}`, { method: "DELETE" });
      item.remove();
    } catch (error) {
      setMessage(error.message, true);
    }
  });

  label.append(checkbox, textWrap);
  item.append(label, deleteButton);
  return item;
}

async function loadTodos() {
  try {
    const data = await api("/api/todos");
    todoList.innerHTML = "";
    data.todos.forEach((todo) => {
      todoList.appendChild(createTodoElement(todo));
    });
  } catch (error) {
    setMessage(error.message, true);
  }
}

async function authAction(endpoint) {
  const username = usernameInput.value.trim();
  const password = passwordInput.value;
  if (!username || !password) {
    setMessage("Введите логин и пароль", true);
    return;
  }
  try {
    const data = await api(endpoint, {
      method: "POST",
      body: JSON.stringify({ username, password })
    });
    setAuthState({ username: data.username });
    passwordInput.value = "";
    setMessage("Успешный вход");
    await loadTodos();
  } catch (error) {
    setMessage(error.message, true);
  }
}

registerBtn.addEventListener("click", () => authAction("/api/register"));
loginBtn.addEventListener("click", () => authAction("/api/login"));

logoutBtn.addEventListener("click", async () => {
  try {
    await api("/api/logout", { method: "POST" });
    setAuthState(null);
    todoList.innerHTML = "";
    setMessage("Вы вышли из аккаунта");
  } catch (error) {
    setMessage(error.message, true);
  }
});

todoForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = todoInput.value.trim();
  if (!text) return;

  try {
    const data = await api("/api/todos", {
      method: "POST",
      body: JSON.stringify({
        text,
        deadline: deadlineInput.value || null
      })
    });
    todoList.prepend(createTodoElement(data.todo));
    todoInput.value = "";
    deadlineInput.value = "";
    todoInput.focus();
  } catch (error) {
    setMessage(error.message, true);
  }
});

async function boot() {
  try {
    const me = await api("/api/me");
    if (me.authenticated) {
      setAuthState(me.user);
      await loadTodos();
    } else {
      setAuthState(null);
    }
  } catch (error) {
    setMessage(error.message, true);
  }
}

boot();
