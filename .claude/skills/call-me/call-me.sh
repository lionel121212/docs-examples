#!/usr/bin/env bash
# Phone the user through Vapi, with Claude as the voice agent's model.
#
#   call-me.sh call "<question or update>" ["<background context>"]
#       Places the call, waits for it to end, prints the transcript and summary.
#   call-me.sh status <call-id>
#       Prints the state of an earlier call.
#
# Configuration (environment variables, never committed):
#   CALL_ME_NUMBER          user's phone number in E.164 form, e.g. +9725XXXXXXXX
#   VAPI_PHONE_NUMBER_ID    id of the Vapi phone number that places the call
#   CALL_ME_MODEL           optional, Claude model for the voice agent
#   CALL_ME_LANGUAGE        optional, default he-IL
#   CALL_ME_VOICE           optional, default he-IL-AvriNeural (Azure)
#   CALL_ME_MAX_WAIT        optional, seconds to wait for the call to end (default 600)
#
# The Vapi API key is not read here: the session's network proxy adds it to
# every request to api.vapi.ai. The bearer value below is only a placeholder.
set -euo pipefail

API="https://api.vapi.ai"
AUTH="Authorization: Bearer placeholder-injected-by-proxy"

die() { echo "call-me: $*" >&2; exit 1; }

api() { # method path [json-body]
  local method=$1 path=$2 body=${3:-}
  local out code
  if [[ -n $body ]]; then
    out=$(curl -sS -w '\n%{http_code}' -X "$method" "$API$path" -H "$AUTH" \
      -H 'Content-Type: application/json' --data-binary @- <<<"$body")
  else
    out=$(curl -sS -w '\n%{http_code}' -X "$method" "$API$path" -H "$AUTH")
  fi
  code=${out##*$'\n'}
  out=${out%$'\n'*}
  [[ $code == 2* ]] || die "Vapi $method $path returned HTTP $code: $out"
  printf '%s' "$out"
}

print_call() { # json
  jq -r '
    "call id:      \(.id)",
    "status:       \(.status)",
    "ended reason: \(.endedReason // "-")",
    "",
    "--- summary ---",
    (.analysis.summary // .summary // "(none)"),
    "",
    "--- transcript ---",
    (.artifact.transcript // .transcript // "(none)")' <<<"$1"
}

cmd_call() {
  local question=${1:-} context=${2:-}
  [[ -n $question ]] || die "usage: call-me.sh call \"<question>\" [\"<context>\"]"
  [[ -n ${CALL_ME_NUMBER:-} ]] || die "CALL_ME_NUMBER is not set"
  [[ -n ${VAPI_PHONE_NUMBER_ID:-} ]] || die "VAPI_PHONE_NUMBER_ID is not set"

  local lang=${CALL_ME_LANGUAGE:-he-IL}
  local voice=${CALL_ME_VOICE:-he-IL-AvriNeural}
  local model=${CALL_ME_MODEL:-claude-sonnet-5-5}

  local system
  system=$(cat <<EOF
You are Claude, the user's AI assistant, phoning them from a Claude Code
session that needs their input. Speak Hebrew unless the user switches language.
Be brief and natural: this is a phone call, not a chat.

Why you are calling:
$question

Background from the session (use it to answer follow-up questions, do not read it out):
${context:-(none)}

Get a clear answer to the question. If the answer is ambiguous, ask once more.
Repeat the decision back to the user in one sentence, thank them, and end the call.
Never invent decisions the user did not make.
EOF
)

  local body
  body=$(jq -n \
    --arg pn "$VAPI_PHONE_NUMBER_ID" --arg num "$CALL_ME_NUMBER" \
    --arg model "$model" --arg sys "$system" --arg lang "$lang" --arg voice "$voice" \
    '{
      phoneNumberId: $pn,
      customer: { number: $num },
      assistant: {
        name: "Claude call-me",
        firstMessage: "היי, זה Claude. יש לי שאלה קצרה לגבי מה שאני עובד עליו.",
        model: { provider: "anthropic", model: $model,
                 messages: [ { role: "system", content: $sys } ] },
        transcriber: { provider: "azure", language: $lang },
        voice: { provider: "azure", voiceId: $voice },
        endCallFunctionEnabled: true,
        maxDurationSeconds: 600
      }
    }')

  local created id
  created=$(api POST /call "$body")
  id=$(jq -r '.id' <<<"$created")
  echo "call-me: call $id placed, waiting for it to end..." >&2

  local deadline=$(( $(date +%s) + ${CALL_ME_MAX_WAIT:-600} )) call status
  while :; do
    call=$(api GET "/call/$id")
    status=$(jq -r '.status' <<<"$call")
    [[ $status == ended ]] && break
    (( $(date +%s) < deadline )) || { echo "call-me: still $status after wait limit" >&2; break; }
    sleep 5
  done
  print_call "$call"
}

case ${1:-} in
  call)   shift; cmd_call "$@" ;;
  status) [[ -n ${2:-} ]] || die "usage: call-me.sh status <call-id>"; print_call "$(api GET "/call/$2")" ;;
  *)      die "usage: call-me.sh call \"<question>\" [\"<context>\"] | status <call-id>" ;;
esac
