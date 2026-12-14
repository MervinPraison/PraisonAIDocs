const { test } = require('node:test');
const assert = require('node:assert/strict');
const recover = require('./recover-docs-final.js');

function fixture() {
  const repository = { full_name: 'owner/docs', default_branch: 'main' };
  const head = { repo: repository, ref: 'pr-branch', sha: 'pr-head' };
  const pr = { state: 'open', draft: false, head, base: { repo: repository, ref: 'main' }, labels: [] };
  const run = {
    path: '.github/workflows/nav-check.yml',
    event: 'pull_request',
    conclusion: 'success',
    head_repository: repository,
    head_sha: head.sha,
    head_branch: head.ref,
  };
  const calls = [];
  const deps = {
    github: { rest: { pulls: { get: async () => ({ data: pr }) } } },
    context: { repo: { owner: 'owner', repo: 'docs' }, payload: { repository, workflow_run: run } },
    core: { info: () => {} },
    mergeGate: {
      resolvePrNumberFromWorkflowRun: async () => 7,
      hasManualOnlyLabel: labels => labels.includes('needs-manual-review'),
      listAllComments: async () => [],
      getHeadCommitDate: async () => '2026-12-09T00:00:00Z',
      hasFinalClaudeReviewTrigger: () => false,
      isStaleFinalAfterPush: () => false,
      shouldSkipFinalRecovery: () => false,
      hasInProgressClaudeAssistant: async () => false,
      shouldSkipStaleFinalRecovery: () => ({ skip: false }),
      FINAL_CLAUDE_REVIEW_BODY: 'existing FINAL request',
    },
    reviewChain: { maybeTriggerClaudeFinal: async (...args) => calls.push(args) },
  };
  return { deps, run, pr, calls };
}

test('successful navigation requests review through the existing chain', async () => {
  const { deps, calls } = fixture();
  await recover(deps);
  assert.deepEqual(calls, [[
    deps.github, 'owner', 'docs', 7, deps.mergeGate.FINAL_CLAUDE_REVIEW_BODY, deps.core,
    { skipCopilot: true, staleRecovery: false },
  ]]);
});

test('ignores fork, non-PR and unsuccessful runs before looking up PRs', async () => {
  for (const change of [
    { head_repository: { full_name: 'fork/docs' } },
    { event: 'push' },
    { conclusion: 'failure' },
  ]) {
    const { deps, run, calls } = fixture();
    Object.assign(run, change);
    deps.mergeGate.resolvePrNumberFromWorkflowRun = () => assert.fail('Unexpected PR lookup');
    await recover(deps);
    assert.equal(calls.length, 0);
  }
});

test('ignores stale heads, drafts, fork PRs and manual-only PRs', async () => {
  for (const update of [
    pr => { pr.head.sha = 'new-head'; },
    pr => { pr.draft = true; },
    pr => { pr.head.repo = { full_name: 'fork/docs' }; },
    pr => { pr.base.ref = 'release'; },
    pr => { pr.labels = [{ name: 'no-auto-merge' }]; },
    pr => { pr.labels = [{ name: 'needs-manual-review' }]; },
  ]) {
    const { deps, pr, calls } = fixture();
    update(pr);
    await recover(deps);
    assert.equal(calls.length, 0);
  }
});

test('recovers stale review requests and respects the existing debounce', async () => {
  const { deps, calls } = fixture();
  deps.mergeGate.hasFinalClaudeReviewTrigger = () => true;
  await recover(deps);
  assert.equal(calls.length, 0);

  deps.mergeGate.isStaleFinalAfterPush = () => true;
  deps.mergeGate.shouldSkipStaleFinalRecovery = () => ({ skip: true, reason: 'waiting' });
  await recover(deps);
  assert.equal(calls.length, 0);

  deps.mergeGate.shouldSkipStaleFinalRecovery = () => ({ skip: false });
  await recover(deps);
  assert.deepEqual(calls[0]?.at(-1), { skipCopilot: true, staleRecovery: true });
});
