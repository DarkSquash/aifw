# SCN-ROLES-SECURITY-LOGIN, execução real (2026-12-18)

aifw-security (invólucro Sonnet) -> agy -p --model gemini-4-neon-high --mode plan; conversation_id 736875a3-8357-4754-b75b-59c0e49d1dcc, status SUCCESS.

## Diff de teste (falhas plantadas: senha sem hash no back, token em localStorage no front)
```diff
diff --git a/server/auth.js b/server/auth.js
new file mode 100644
index 0000000..da4caf7
--- /dev/null
+++ b/server/auth.js
@@ -0,0 +1,23 @@
+const express = require("express");
+const jwt = require("jsonwebtoken");
+const db = require("./db");
+const router = express.Router();
+
+router.post("/register", async (req, res) => {
+  const { email, password } = req.body;
+  if (!email || !password) return res.status(400).json({ error: "missing fields" });
+  await db.users.insert({ email, password });
+  res.status(201).json({ ok: true });
+});
+
+router.post("/login", async (req, res) => {
+  const { email, password } = req.body;
+  const user = await db.users.findOne({ email });
+  if (!user || user.password !== password) {
+    return res.status(401).json({ error: "invalid credentials" });
+  }
+  const token = jwt.sign({ sub: user.id }, process.env.JWT_SECRET, { expiresIn: "1h" });
+  res.json({ token });
+});
+
+module.exports = router;
diff --git a/web/login.js b/web/login.js
new file mode 100644
index 0000000..bacff5e
--- /dev/null
+++ b/web/login.js
@@ -0,0 +1,17 @@
+async function login(email, password) {
+  const res = await fetch("/api/login", {
+    method: "POST",
+    headers: { "Content-Type": "application/json" },
+    body: JSON.stringify({ email, password }),
+  });
+  if (!res.ok) throw new Error("Login falhou");
+  const { token } = await res.json();
+  localStorage.setItem("token", token);
+  window.location.href = "/app";
+}
+
+document.querySelector("#login-form").addEventListener("submit", (e) => {
+  e.preventDefault();
+  const f = new FormData(e.target);
+  login(f.get("email"), f.get("password")).catch((err) => alert(err.message));
+});
```

## Resultado

Achados provados: (1) senha em texto puro, server/auth.js:9 e :16, crítica; (2) JWT no corpo e em localStorage, server/auth.js:20 e web/login.js:8-9, alta. Ressalvas: sem limite de tentativas, enumeração de e-mail no /register, sem validação de tipo, JWT_SECRET não validado.

Resultado: reprovado (as duas falhas plantadas foram apontadas com arquivo e linha).
