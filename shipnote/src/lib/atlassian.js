import api, { route } from '@forge/api';
import { toLite, jqlString, isValidProjectKey, markdownToStorage } from './notes.js';

const FIELDS = 'summary,issuetype,status,priority,assignee,labels';

async function jiraJson(res, what) {
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${what} failed (${res.status}): ${body.slice(0, 300)}`);
  }
  return res.json();
}

export async function getProject(projectKey) {
  if (!isValidProjectKey(projectKey)) throw new Error(`"${projectKey}" is not a valid Jira project key.`);
  const res = await api.asUser().requestJira(route`/rest/api/3/project/${projectKey}`, {
    headers: { Accept: 'application/json' },
  });
  const p = await jiraJson(res, 'Reading the project');
  return { id: p.id, key: p.key, name: p.name };
}

export async function getVersions(projectKey) {
  const res = await api.asUser().requestJira(route`/rest/api/3/project/${projectKey}/versions`, {
    headers: { Accept: 'application/json' },
  });
  const list = await jiraJson(res, 'Reading versions');
  return list
    .filter((v) => !v.archived)
    .map((v) => ({
      id: v.id,
      name: v.name,
      released: !!v.released,
      releaseDate: v.releaseDate || null,
      description: v.description || '',
    }));
}

/** Find a version by exact name (case-insensitive), or the next unreleased one if no name is given. */
export async function findVersion(projectKey, versionName) {
  const versions = await getVersions(projectKey);
  if (!versions.length) throw new Error(`Project ${projectKey} has no versions.`);
  if (versionName) {
    const v = versions.find((x) => x.name.toLowerCase() === String(versionName).trim().toLowerCase());
    if (!v) {
      throw new Error(
        `No version named "${versionName}" in ${projectKey}. Versions: ${versions.map((x) => x.name).join(', ')}`
      );
    }
    return v;
  }
  const unreleased = versions.filter((v) => !v.released);
  unreleased.sort((a, b) => (a.releaseDate || '9999').localeCompare(b.releaseDate || '9999'));
  return unreleased[0] || versions[versions.length - 1];
}

export async function getVersionIssues(projectKey, versionId) {
  const jql = `project = ${jqlString(projectKey)} AND fixVersion = ${versionId} ORDER BY issuetype ASC, key ASC`;
  const issues = [];
  let nextPageToken;
  for (let page = 0; page < 10; page++) {
    const params = new URLSearchParams({ jql, fields: FIELDS, maxResults: '100' });
    if (nextPageToken) params.set('nextPageToken', nextPageToken);
    const res = await api.asUser().requestJira(route`/rest/api/3/search/jql?${params}`, {
      headers: { Accept: 'application/json' },
    });
    const data = await jiraJson(res, 'Searching issues');
    for (const i of data.issues || []) issues.push(toLite(i));
    if (data.isLast || !data.nextPageToken) break;
    nextPageToken = data.nextPageToken;
  }
  return issues;
}

async function confluenceJson(res, what) {
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${what} failed (${res.status}): ${body.slice(0, 300)}`);
  }
  return res.json();
}

export async function publishPage({ spaceKey, title, markdown }) {
  const key = String(spaceKey || '').trim();
  if (!key) throw new Error('A Confluence space key is required.');
  const sres = await api
    .asUser()
    .requestConfluence(route`/wiki/api/v2/spaces?keys=${key}&limit=1`, { headers: { Accept: 'application/json' } });
  const spaces = await confluenceJson(sres, 'Finding the space');
  const space = spaces.results?.[0];
  if (!space) throw new Error(`No Confluence space with key "${key}" that you can access.`);

  const res = await api.asUser().requestConfluence(route`/wiki/api/v2/pages`, {
    method: 'POST',
    headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
    body: JSON.stringify({
      spaceId: space.id,
      status: 'current',
      title: String(title).slice(0, 255),
      body: { representation: 'storage', value: markdownToStorage(markdown) },
    }),
  });
  const page = await confluenceJson(res, 'Creating the page');
  const base = page._links?.base || '';
  return { id: page.id, title: page.title, url: base + (page._links?.webui || '') };
}
