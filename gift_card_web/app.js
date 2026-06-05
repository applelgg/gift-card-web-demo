const state = {
  brand: "",
  cardNumber: "",
  pin: "",
  amountHint: null,
  currencyHint: "",
  messages: [],
  log: []
};

const brandAliases = {
  apple: "Apple",
  itunes: "Apple",
  amazon: "Amazon",
  steam: "Steam",
  razer: "Razer Gold",
  google: "Google Play",
  play: "Google Play",
  sephora: "Sephora",
  walmart: "Walmart",
  target: "Target",
  ebay: "eBay",
  nike: "Nike"
};

const rates = {
  Apple: 0.78,
  Amazon: 0.75,
  Steam: 0.7,
  "Google Play": 0.68,
  "Razer Gold": 0.66,
  Sephora: 0.62,
  Walmart: 0.6,
  Target: 0.6,
  eBay: 0.58,
  Nike: 0.55
};

const selectors = {
  form: document.querySelector("#messageForm"),
  input: document.querySelector("#customerMessage"),
  chatLog: document.querySelector("#chatLog"),
  status: document.querySelector("#workflowStatus"),
  brand: document.querySelector("#brandValue"),
  card: document.querySelector("#cardValue"),
  pin: document.querySelector("#pinValue"),
  amount: document.querySelector("#amountValue"),
  checkTool: document.querySelector("#checkTool"),
  offerTool: document.querySelector("#offerTool"),
  draft: document.querySelector("#replyDraft"),
  log: document.querySelector("#executionLog"),
  reset: document.querySelector("#resetBtn"),
  copy: document.querySelector("#copyBtn"),
  confirm: document.querySelector("#confirmBtn"),
  guardrail: document.querySelector("#guardrailNote")
};

function detectBrand(text) {
  const lower = text.toLowerCase();
  const words = lower.split(/[^a-z0-9]+/).filter(Boolean);
  for (const word of words) {
    if (brandAliases[word]) return brandAliases[word];
  }
  return "";
}

function detectCurrency(text) {
  const lower = text.toLowerCase();
  if (/\busd?\b|\bus\b|\$\s*\d/.test(lower)) return "USD";
  if (/\beur\b|€/.test(lower)) return "EUR";
  if (/\bgbp\b|£/.test(lower)) return "GBP";
  return "";
}

function detectAmount(text, detectedBrand, detectedCurrency) {
  const searchableText = text.replace(/\bpin\b[^a-z0-9]*\d{3,10}/gi, " ");

  const hasAmountContext =
    Boolean(detectedBrand) ||
    Boolean(detectedCurrency) ||
    /\b(amount|balance|value)\b/i.test(searchableText);

  if (!hasAmountContext) return null;

  const explicitValue = searchableText.match(/\b(?:amount|balance|value)\b[^0-9$€£]*(?:[$€£]\s*)?(\d{2,5})(?:\.\d{1,2})?/i);
  const match = explicitValue || searchableText.match(/(?:^|[^a-z0-9])(?:[$€£]\s*)?(\d{2,5})(?:\.\d{1,2})?(?=$|[^a-z0-9])/i);
  if (!match) return null;
  const amount = Number(match[1]);
  if (Number.isNaN(amount)) return null;
  return amount;
}

function detectPin(text) {
  const pinLabel = text.match(/\bpin\b[^a-z0-9]*(\d{3,10})/i);
  if (pinLabel) return pinLabel[1];

  const trimmed = text.trim();
  if (/^\d{3,10}$/.test(trimmed) && state.cardNumber) return trimmed;
  return "";
}

function detectCardNumber(text) {
  const withoutPin = text.replace(/\bpin\b[^a-z0-9]*\d{3,10}/gi, " ");
  const tokens = withoutPin.match(/[a-z0-9-]{8,}/gi) || [];
  const token = tokens.find((candidate) => {
    const lower = candidate.toLowerCase();
    return !brandAliases[lower] && !/^\d+$/.test(candidate);
  });
  return token || "";
}

function extractDetails(message) {
  const brand = detectBrand(message);
  const cardNumber = detectCardNumber(message);
  const pin = detectPin(message);
  const currency = detectCurrency(message);
  const amount = detectAmount(message, brand, currency);

  if (brand) state.brand = brand;
  if (cardNumber) state.cardNumber = cardNumber;
  if (pin) state.pin = pin;
  if (amount) state.amountHint = amount;
  if (currency) state.currencyHint = currency;

  return { brand, cardNumber, pin, amount, currency };
}

function missingFields() {
  const missing = [];
  if (!state.brand) missing.push("brand");
  if (!state.cardNumber) missing.push("card number");
  if (!state.pin) missing.push("PIN");
  return missing;
}

function checkGiftCard({ brand, cardNumber, pin }) {
  const invalid = /bad|fake|invalid/i.test(cardNumber) || pin === "0000";
  const balance = state.amountHint || 100;
  const currency = state.currencyHint || "USD";

  return invalid
    ? { valid: false, reason: "Invalid card or PIN" }
    : { valid: true, brand, balance, currency, checkedBy: "free checker tool" };
}

function calculateOffer({ brand, balance, currency }) {
  const rate = rates[brand] || 0.55;
  return {
    offer_amount: Number((balance * rate).toFixed(2)),
    currency,
    rate
  };
}

function buildMissingDraft(missing) {
  if (missing.length === 3) {
    return "Thanks. Please send the gift card brand, card number, and PIN so we can check it.";
  }

  if (missing.includes("card number") && missing.includes("PIN") && state.brand) {
    return `Thanks. Please send the ${state.brand} gift card number and PIN so we can check it.`;
  }

  if (missing.includes("PIN") && state.brand) {
    return `Thanks. Please send the ${state.brand} gift card PIN as well so we can check it.`;
  }

  if (missing.includes("card number") && state.brand) {
    return `Thanks. Please send the ${state.brand} gift card number as well so we can check it.`;
  }

  return `Thanks. Please send the missing information: ${missing.join(", ")}.`;
}

function setStatus(text, className) {
  selectors.status.textContent = text;
  selectors.status.className = `status-pill ${className || ""}`.trim();
}

function setToolState(checkState, offerState) {
  selectors.checkTool.className = `tool-row ${checkState || ""}`.trim();
  selectors.offerTool.className = `tool-row ${offerState || ""}`.trim();
}

function addLog(entry) {
  state.log.push({ time: new Date().toLocaleTimeString(), ...entry });
}

function addMessage(role, text) {
  state.messages.push({ role, text });
}

function render() {
  selectors.brand.textContent = state.brand || "-";
  selectors.card.textContent = state.cardNumber || "-";
  selectors.pin.textContent = state.pin ? maskPin(state.pin) : "-";
  selectors.amount.textContent = state.amountHint
    ? `${state.currencyHint || "USD"} ${state.amountHint}`
    : "-";

  selectors.chatLog.innerHTML = state.messages
    .map((message) => {
      const roleClass = message.role === "assistant" ? " assistant" : "";
      const label = message.role === "assistant" ? "Assistant draft" : "Customer";
      return `<div class="message${roleClass}"><span class="message-label">${label}</span>${escapeHtml(message.text)}</div>`;
    })
    .join("");
  selectors.chatLog.scrollTop = selectors.chatLog.scrollHeight;
  selectors.log.textContent = JSON.stringify(state.log, null, 2);
}

function maskPin(pin) {
  if (pin.length <= 2) return "*".repeat(pin.length);
  return `${"*".repeat(pin.length - 2)}${pin.slice(-2)}`;
}

function escapeHtml(value) {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function runAssistant(message) {
  extractDetails(message);
  addLog({
    step: "extract_fields",
    state: {
      brand: state.brand || null,
      card_number: state.cardNumber || null,
      pin_present: Boolean(state.pin),
      amount_hint: state.amountHint,
      currency_hint: state.currencyHint || null
    }
  });

  const missing = missingFields();
  if (missing.length > 0) {
    const draft = buildMissingDraft(missing);
    selectors.draft.value = draft;
    addMessage("assistant", draft);
    addLog({ step: "missing_information", missing, tool_calls: [] });
    setStatus("Needs info", "missing");
    setToolState("skipped", "skipped");
    selectors.guardrail.textContent = "No tool call was made because required information is missing.";
    render();
    return;
  }

  setToolState("active", "");
  addLog({
    tool: "check_gift_card",
    arguments: {
      brand: state.brand,
      card_number: state.cardNumber,
      pin: "[masked]"
    }
  });

  const checkResult = checkGiftCard({
    brand: state.brand,
    cardNumber: state.cardNumber,
    pin: state.pin
  });
  addLog({ tool: "check_gift_card", result: checkResult });

  if (!checkResult.valid) {
    const draft = `Sorry, we were unable to verify this ${state.brand} gift card. Please check the card number and PIN and send them again.`;
    selectors.draft.value = draft;
    addMessage("assistant", draft);
    setStatus("Invalid", "invalid");
    setToolState("done", "skipped");
    selectors.guardrail.textContent = "The offer tool was not called because the card check failed.";
    render();
    return;
  }

  setToolState("done", "active");
  addLog({
    tool: "calculate_offer",
    arguments: {
      brand: checkResult.brand,
      balance: checkResult.balance,
      currency: checkResult.currency
    }
  });

  const offer = calculateOffer({
    brand: checkResult.brand,
    balance: checkResult.balance,
    currency: checkResult.currency
  });
  addLog({ tool: "calculate_offer", result: offer });

  const symbol = offer.currency === "USD" ? "$" : `${offer.currency} `;
  const draft = `Your ${state.brand} gift card has been checked successfully. The available balance is ${symbol}${checkResult.balance}, and our offer is ${symbol}${offer.offer_amount}. Please confirm if you would like to proceed.`;
  selectors.draft.value = draft;
  addMessage("assistant", draft);
  setStatus("Draft ready", "ready");
  setToolState("done", "done");
  selectors.guardrail.textContent = "Draft prepared only. A human must review before sending or taking payment action.";
  render();
}

selectors.form.addEventListener("submit", (event) => {
  event.preventDefault();
  const message = selectors.input.value.trim();
  if (!message) return;
  addMessage("customer", message);
  selectors.input.value = "";
  runAssistant(message);
});

selectors.reset.addEventListener("click", () => {
  state.brand = "";
  state.cardNumber = "";
  state.pin = "";
  state.amountHint = null;
  state.currencyHint = "";
  state.messages = [];
  state.log = [];
  selectors.draft.value = "";
  selectors.guardrail.textContent = "The assistant never promises payment and never sends messages automatically.";
  setStatus("Waiting", "");
  setToolState("", "");
  render();
});

selectors.copy.addEventListener("click", async () => {
  if (!selectors.draft.value) return;
  await navigator.clipboard.writeText(selectors.draft.value);
  selectors.guardrail.textContent = "Draft copied. It still requires human confirmation before sending.";
});

selectors.confirm.addEventListener("click", () => {
  if (!selectors.draft.value) return;
  selectors.guardrail.textContent = "Marked as reviewed. This page still does not send WhatsApp messages or trigger payment.";
});

render();
