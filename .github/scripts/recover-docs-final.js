async function recoverDocsFinal({ github, context, core, mergeGate, reviewChain }) {
  const { owner, repo } = context.repo;
  const repository = `${owner}/${repo}`;
  const run = context.payload.workflow_run;
  if (run?.path !== '.github/workflows/nav-check.yml' ||
      run.event !== 'pull_request' || run.conclusion !== 'success' ||
      run.head_repository?.full_name !== repository || !run.head_sha) {
    return;
  }

  const number = await mergeGate.resolvePrNumberFromWorkflowRun(github, owner, repo, run);
  if (!number) {
    core.info('No open pull request resolved from navigation run');
    return;
  }
  const { data: pr } = await github.rest.pulls.get({ owner, repo, pull_number: number });
  if (pr.state !== 'open' || pr.draft || pr.head.repo?.full_name !== repository ||
      pr.base.repo?.full_name !== repository ||
      pr.base.ref !== context.payload.repository.default_branch ||
      pr.head.sha !== run.head_sha || pr.head.ref !== run.head_branch) {
    core.info(`PR #${number}: navigation result is for a different head or an ineligible PR`);
    return;
  }

  const labels = pr.labels.map(label => label.name);
  if (labels.includes('no-auto-merge') || labels.includes('claude-conflict-pending') ||
      mergeGate.hasManualOnlyLabel(labels)) {
    core.info(`PR #${number}: review deferred by label`);
    return;
  }

  const comments = await mergeGate.listAllComments(github, owner, repo, number);
  const headPushedAt = await mergeGate.getHeadCommitDate(github, owner, repo, number);
  if (!headPushedAt) {
    core.info(`PR #${number}: could not determine the head commit date`);
    return;
  }
  const hasFinal = mergeGate.hasFinalClaudeReviewTrigger(comments);
  const staleRecovery = hasFinal && mergeGate.isStaleFinalAfterPush(comments, headPushedAt);
  if (hasFinal && !staleRecovery) {
    core.info(`PR #${number}: FINAL request already covers this head`);
    return;
  }
  if (mergeGate.shouldSkipFinalRecovery(comments, headPushedAt) ||
      await mergeGate.hasInProgressClaudeAssistant(github, owner, repo, number)) {
    core.info(`PR #${number}: Claude review is pending or within the cooldown`);
    return;
  }
  if (staleRecovery) {
    const result = mergeGate.shouldSkipStaleFinalRecovery(comments, headPushedAt);
    if (result.skip) {
      core.info(`PR #${number}: ${result.reason}`);
      return;
    }
  }
  await reviewChain.maybeTriggerClaudeFinal(
    github, owner, repo, number, mergeGate.FINAL_CLAUDE_REVIEW_BODY, core,
    { skipCopilot: true, staleRecovery }
  );
}

module.exports = recoverDocsFinal;
