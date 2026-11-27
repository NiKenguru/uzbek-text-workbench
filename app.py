from typing import Literal

from akademtranslit import convert
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Uzbek Text Workbench")
Script = Literal["latin_1995", "cyrillic"]


class TextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)
    source: Script
    target: Script


@app.post("/api/transliterate")
def transliterate(payload: TextRequest):
    result = payload.text
    if payload.source != payload.target:
        result = convert(result, source=payload.source, target=payload.target)
    return {"text": result}


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home():
    return """<!doctype html>
<html lang="uz"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Uzbek Text Workbench</title>
<style>
body{font:1rem/1.55 system-ui;max-width:43rem;margin:3rem auto;padding:0 1.2rem;background:#f5f3eb;color:#203331}label{display:block;margin:.6rem 0}textarea{box-sizing:border-box;width:100%;font:inherit;padding:.8rem}button,select{font:inherit;padding:.4rem}.links{margin-top:1rem}
</style>
<main><h1>Lotin va kirill o‘rtasida o‘girish</h1>
<p>O‘zbekcha matnni kiriting va kerakli yozuvni tanlang.</p>
<form id="form">
<label>Yo‘nalish <select id="source"><option value="latin_1995">Lotin → Kirill</option><option value="cyrillic">Kirill → Lotin</option></select></label>
<label for="input">Matn</label><textarea id="input" required maxlength="10000" rows="6"></textarea>
<button>O‘girish</button></form>
<label for="output">Natija</label><textarea id="output" readonly rows="6"></textarea>
<p id="status" role="status"></p><a href="/docs">API hujjatlari</a></main>
<script>
const field = id => document.getElementById(id);
field("form").onsubmit = async event => {
  event.preventDefault();
  const button = field("form").querySelector("button");
  button.disabled = true;
  const source = field("source").value;
  field("status").textContent = "Yuklanmoqda…";
  field("output").value = "";
  try {
    const response = await fetch("/api/transliterate", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({text: field("input").value, source,
        target: source === "cyrillic" ? "latin_1995" : "cyrillic"})
    });
    if (!response.ok) throw new Error("Request failed");
    field("output").value = (await response.json()).text;
    field("status").textContent = "Tayyor.";
  } catch {
    field("status").textContent = "Matnni o‘girib bo‘lmadi.";
  } finally {
    button.disabled = false;
  }
};
</script></html>"""
