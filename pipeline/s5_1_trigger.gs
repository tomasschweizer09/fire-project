/**
 * Stage 5.1: starts the live runner every 10 minutes. It runs in the owner's Google account (script.google.com, free),
 * because GitHub's own schedule (.github/workflows/live.yml) starts late or not at all.
 *
 * Needs a GitHub fine-grained token for the repo fire-project only, permission "Actions: Read and write", saved in
 * Project Settings > Script properties as GITHUB_TOKEN. Never write the token in this file.
 *
 * Run "setup" once: it starts the live runner straight away and then every 10 minutes. Run "stop" to switch it off.
 */
const URL = 'https://api.github.com/repos/tomasschweizer09/fire-project/actions/workflows/live.yml/dispatches';

function setup() {
  stop();
  ScriptApp.newTrigger('start').timeBased().everyMinutes(10).create();
  start();
  console.log('Timer on: ' + ScriptApp.getProjectTriggers().length + ' trigger, every 10 minutes');
}

function start() {
  const token = PropertiesService.getScriptProperties().getProperty('GITHUB_TOKEN');
  if (!token) throw new Error('GITHUB_TOKEN is missing in Project Settings > Script properties');
  UrlFetchApp.fetch(URL, {            // fails loudly (Google emails a summary) if GitHub says no
    method: 'post',
    contentType: 'application/json',
    headers: { Authorization: 'Bearer ' + token.trim(), Accept: 'application/vnd.github+json' },
    payload: JSON.stringify({ ref: 'main' }),
  });
}

function stop() {
  ScriptApp.getProjectTriggers().forEach(t => ScriptApp.deleteTrigger(t));
}
