#!/usr/bin/env node
const fs = require('fs');
const path = require('path');
const { Client } = require('pg');

const demoDir = __dirname;
const finalGateResultPath = path.join(demoDir, 'final-gate-result.json');
const outputJsonPath = path.join(demoDir, 'step-results.json');
const outputMdPath = path.join(demoDir, 'step-results.md');

function readFinalGateResult() {
  if (!fs.existsSync(finalGateResultPath)) {
    return null;
  }
  try {
    const raw = fs.readFileSync(finalGateResultPath, 'utf8').replace(/^\uFEFF/, '');
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

function toIso(value) {
  return new Date(value).toISOString();
}

function formatStepLine(step) {
  if (step.type === 'transition') {
    const gateText = step.gateCheck
      ? ` | gate=${step.gateCheck.subjectType}:${step.gateCheck.passed ? 'passed' : 'failed'}`
      : '';
    return `| ${step.step} | ${step.at} | transition | ${step.fromState ?? '-'} -> ${step.toState} | ${step.actorType}:${step.actorId} | ${step.reason ?? '-'}${gateText} |`;
  }
  return `| ${step.step} | ${step.at} | approval | ${step.subjectType}:${step.action} (${step.subjectId}) | ${step.actorType}:${step.actorId} | ${step.reason ?? '-'} |`;
}

async function main() {
  const argWorkItemId = process.argv[2];
  const finalGateResult = readFinalGateResult();
  const workItemId = argWorkItemId || finalGateResult?.workItemId;

  if (!workItemId) {
    throw new Error('workItemId is required (arg or demo/final-gate-result.json)');
  }

  const connectionString =
    process.env.DATABASE_URL || 'postgresql://uwb:uwb@127.0.0.1:55432/uwb';
  const client = new Client({ connectionString });
  await client.connect();

  try {
    const wiRes = await client.query(
      `
      select id, title, state, repository_id, issue_number, created_at, updated_at
      from work_items
      where id = $1
      `,
      [workItemId]
    );

    if (wiRes.rows.length === 0) {
      throw new Error(`work item not found: ${workItemId}`);
    }

    const transitionRes = await client.query(
      `
      select id, from_state, to_state, actor_type, actor_id, reason, created_at
      from state_transitions
      where work_item_id = $1
      order by created_at asc
      `,
      [workItemId]
    );

    const approvalRes = await client.query(
      `
      select id, subject_type, subject_id, action, actor_type, actor_id, reason, created_at
      from approval_events
      where work_item_id = $1
      order by created_at asc
      `,
      [workItemId]
    );

    const approvals = approvalRes.rows.map((row) => ({
      id: row.id,
      type: 'approval',
      at: toIso(row.created_at),
      subjectType: row.subject_type,
      subjectId: row.subject_id,
      action: row.action,
      actorType: row.actor_type,
      actorId: row.actor_id,
      reason: row.reason || null
    }));

    const transitions = transitionRes.rows.map((row) => ({
      id: row.id,
      type: 'transition',
      at: toIso(row.created_at),
      fromState: row.from_state || null,
      toState: row.to_state,
      actorType: row.actor_type,
      actorId: row.actor_id,
      reason: row.reason || null
    }));

    const timeline = [...transitions, ...approvals].sort((a, b) => {
      const ta = new Date(a.at).getTime();
      const tb = new Date(b.at).getTime();
      if (ta !== tb) {
        return ta - tb;
      }
      if (a.type === b.type) {
        return 0;
      }
      return a.type === 'approval' ? -1 : 1;
    });

    const approvalsByType = approvals.reduce((acc, item) => {
      if (!acc[item.subjectType]) {
        acc[item.subjectType] = [];
      }
      acc[item.subjectType].push(item);
      return acc;
    }, {});

    const steps = timeline.map((item, index) => {
      const step = { step: index + 1, ...item };

      if (item.type === 'transition' && item.toState === 'APPROVED_FOR_DEV') {
        const planApprovals = approvalsByType.plan || [];
        const latestBeforeTransition = [...planApprovals]
          .filter((approval) => new Date(approval.at).getTime() <= new Date(item.at).getTime())
          .sort((a, b) => new Date(b.at).getTime() - new Date(a.at).getTime())[0];
        step.gateCheck = {
          subjectType: 'plan',
          passed: Boolean(latestBeforeTransition && latestBeforeTransition.action === 'approved'),
          referenceApprovalId: latestBeforeTransition?.id || null
        };
      }

      if (item.type === 'transition' && item.toState === 'MERGE_READY') {
        const mergeApprovals = approvalsByType.merge || [];
        const latestBeforeTransition = [...mergeApprovals]
          .filter((approval) => new Date(approval.at).getTime() <= new Date(item.at).getTime())
          .sort((a, b) => new Date(b.at).getTime() - new Date(a.at).getTime())[0];
        step.gateCheck = {
          subjectType: 'merge',
          passed: Boolean(latestBeforeTransition && latestBeforeTransition.action === 'approved'),
          referenceApprovalId: latestBeforeTransition?.id || null
        };
      }

      return step;
    });

    const workItem = wiRes.rows[0];
    const result = {
      generatedAt: new Date().toISOString(),
      workItem: {
        id: workItem.id,
        title: workItem.title,
        state: workItem.state,
        repositoryId: workItem.repository_id,
        issueNumber: workItem.issue_number,
        createdAt: toIso(workItem.created_at),
        updatedAt: toIso(workItem.updated_at)
      },
      summary: {
        transitionCount: transitions.length,
        approvalCount: approvals.length,
        finalState: workItem.state
      },
      steps
    };

    fs.writeFileSync(outputJsonPath, JSON.stringify(result, null, 2), 'utf8');

    const lines = [];
    lines.push('# Final Gate Demo Step Results');
    lines.push('');
    lines.push(`- Generated At: ${result.generatedAt}`);
    lines.push(`- Work Item ID: ${result.workItem.id}`);
    lines.push(`- Title: ${result.workItem.title}`);
    lines.push(`- Final State: ${result.summary.finalState}`);
    lines.push(`- Transition Count: ${result.summary.transitionCount}`);
    lines.push(`- Approval Count: ${result.summary.approvalCount}`);
    lines.push('');
    lines.push('| Step | Timestamp (UTC) | Type | Event | Actor | Note |');
    lines.push('| --- | --- | --- | --- | --- | --- |');
    for (const step of steps) {
      lines.push(formatStepLine(step));
    }
    lines.push('');
    lines.push('## Gate Checks');
    lines.push('');
    for (const step of steps.filter((s) => s.type === 'transition' && s.gateCheck)) {
      lines.push(
        `- ${step.toState}: ${step.gateCheck.subjectType} gate ${step.gateCheck.passed ? 'passed' : 'failed'} (approvalId: ${step.gateCheck.referenceApprovalId ?? 'none'})`
      );
    }
    lines.push('');

    fs.writeFileSync(outputMdPath, lines.join('\n'), 'utf8');

    process.stdout.write(
      JSON.stringify(
        {
          workItemId: result.workItem.id,
          finalState: result.summary.finalState,
          outputJson: outputJsonPath,
          outputMarkdown: outputMdPath
        },
        null,
        2
      )
    );
  } finally {
    await client.end();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exit(1);
});
