import Resolver from '@forge/resolver';
import { getProject, getVersions, findVersion, getVersionIssues, publishPage } from './lib/atlassian.js';
import { readiness, draftMarkdown, isValidProjectKey } from './lib/notes.js';

// ---------- UI resolver (Jira project page) ----------

const resolver = new Resolver();

resolver.define('getVersions', async ({ context }) => {
  const projectKey = context.extension.project.key;
  const versions = await getVersions(projectKey);
  return { projectKey, versions };
});

resolver.define('getReport', async ({ payload, context }) => {
  const projectKey = context.extension.project.key;
  const project = await getProject(projectKey);
  const versions = await getVersions(projectKey);
  const version = versions.find((v) => v.id === String(payload.versionId));
  if (!version) throw new Error('That version no longer exists.');
  const issues = await getVersionIssues(projectKey, version.id);
  return {
    project,
    version,
    report: readiness(issues, version),
    notes: draftMarkdown(project.name, version.name, issues),
  };
});

resolver.define('publish', async ({ payload }) => {
  return publishPage({ spaceKey: payload.spaceKey, title: payload.title, markdown: payload.markdown });
});

export const handler = resolver.getDefinitions();

// ---------- Rovo agent actions ----------

function projectKeyFrom(payload) {
  const k = (payload.projectKey || payload.context?.jira?.projectKey || '').toString().trim().toUpperCase();
  if (!isValidProjectKey(k)) {
    throw new Error('Tell me which Jira project to use, for example "project key ABC".');
  }
  return k;
}

export async function getReleaseReport(payload) {
  try {
    const projectKey = projectKeyFrom(payload);
    const project = await getProject(projectKey);
    const version = await findVersion(projectKey, payload.version);
    const issues = await getVersionIssues(projectKey, version.id);
    return {
      project,
      version,
      readiness: readiness(issues, version),
      draftNotes: draftMarkdown(project.name, version.name, issues),
      issues: issues.map(({ key, summary, type, status, priority, assignee, labels }) => ({
        key,
        summary,
        type,
        status,
        priority,
        assignee,
        labels,
      })),
    };
  } catch (e) {
    return { error: e.message };
  }
}

export async function listVersions(payload) {
  try {
    const projectKey = projectKeyFrom(payload);
    return { projectKey, versions: await getVersions(projectKey) };
  } catch (e) {
    return { error: e.message };
  }
}

export async function publishReleaseNotes(payload) {
  try {
    if (!payload.markdown || !String(payload.markdown).trim()) throw new Error('The release notes text is empty.');
    const page = await publishPage({
      spaceKey: payload.spaceKey,
      title: payload.title || 'Release notes',
      markdown: payload.markdown,
    });
    return { published: true, ...page };
  } catch (e) {
    return { published: false, error: e.message };
  }
}
