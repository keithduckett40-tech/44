import React, { useEffect, useState } from 'react';
import ForgeReconciler, {
  Box,
  Button,
  Heading,
  Inline,
  Label,
  Lozenge,
  ProgressBar,
  SectionMessage,
  Select,
  Spinner,
  Stack,
  Text,
  TextArea,
  Textfield,
  Link,
  DynamicTable,
} from '@forge/react';
import { invoke } from '@forge/bridge';

const VERDICT_APPEARANCE = {
  'Ready to ship': 'success',
  'On track': 'inprogress',
  'At risk': 'removed',
  Empty: 'default',
};

function dueText(days) {
  if (days === null || days === undefined) return 'No release date set';
  if (days < 0) return `${-days} day${days === -1 ? '' : 's'} overdue`;
  if (days === 0) return 'Due today';
  return `Due in ${days} day${days === 1 ? '' : 's'}`;
}

const App = () => {
  const [versions, setVersions] = useState(null);
  const [selected, setSelected] = useState(null);
  const [data, setData] = useState(null);
  const [notes, setNotes] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [spaceKey, setSpaceKey] = useState('');
  const [published, setPublished] = useState(null);
  const [publishing, setPublishing] = useState(false);

  useEffect(() => {
    invoke('getVersions')
      .then(({ versions }) => {
        setVersions(versions);
        const next = versions.find((v) => !v.released) || versions[versions.length - 1];
        if (next) setSelected({ label: next.name, value: next.id });
      })
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!selected) return;
    setLoading(true);
    setError(null);
    setPublished(null);
    invoke('getReport', { versionId: selected.value })
      .then((d) => {
        setData(d);
        setNotes(d.notes);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [selected]);

  const publish = async () => {
    setPublishing(true);
    setError(null);
    try {
      const page = await invoke('publish', {
        spaceKey,
        title: `${data.project.name} ${data.version.name} release notes`,
        markdown: notes,
      });
      setPublished(page);
    } catch (e) {
      setError(e.message);
    } finally {
      setPublishing(false);
    }
  };

  if (error && !versions) return <SectionMessage appearance="error"><Text>{error}</Text></SectionMessage>;
  if (!versions) return <Spinner label="Loading versions" />;
  if (!versions.length) {
    return (
      <SectionMessage title="No versions yet" appearance="information">
        <Text>Create a version under Releases and add issues to it with Fix version. Shipnote will then score it here.</Text>
      </SectionMessage>
    );
  }

  const r = data?.report;

  return (
    <Stack space="space.300">
      <Inline space="space.200" alignBlock="end">
        <Box xcss={{ width: '320px' }}>
          <Label labelFor="version">Version</Label>
          <Select
            inputId="version"
            value={selected}
            onChange={setSelected}
            options={versions.map((v) => ({ label: `${v.name}${v.released ? ' (released)' : ''}`, value: v.id }))}
          />
        </Box>
      </Inline>

      {error && (
        <SectionMessage appearance="error">
          <Text>{error}</Text>
        </SectionMessage>
      )}
      {loading && <Spinner label="Checking the version" />}

      {r && !loading && (
        <Stack space="space.200">
          <Inline space="space.150" alignBlock="center">
            <Heading size="medium">Readiness {r.score}/100</Heading>
            <Lozenge appearance={VERDICT_APPEARANCE[r.verdict] || 'default'} isBold>
              {r.verdict}
            </Lozenge>
            <Text>{dueText(r.daysLeft)}</Text>
          </Inline>
          <ProgressBar value={r.total ? r.done / r.total : 0} appearance={r.verdict === 'At risk' ? 'default' : 'success'} />
          <Text>
            {r.done} of {r.total} issues done ({r.percentDone}%). {r.open} open.
          </Text>

          {r.risks.length > 0 && (
            <SectionMessage title="What could hold this release" appearance="warning">
              {r.risks.map((x) => (
                <Text key={x}>• {x}</Text>
              ))}
            </SectionMessage>
          )}

          {r.blockers.length > 0 && (
            <DynamicTable
              caption="Open high-priority issues"
              head={{ cells: [{ key: 'k', content: 'Issue' }, { key: 's', content: 'Summary' }, { key: 'p', content: 'Priority' }, { key: 'st', content: 'Status' }] }}
              rows={r.blockers.map((b) => ({
                key: b.key,
                cells: [
                  { key: 'k', content: <Link href={`/browse/${b.key}`}>{b.key}</Link> },
                  { key: 's', content: b.summary },
                  { key: 'p', content: b.priority },
                  { key: 'st', content: b.status },
                ],
              }))}
            />
          )}

          <Heading size="small">Release notes draft</Heading>
          <Text>Built from done issues, grouped by type. Issues labelled "internal" are left out. Edit freely before publishing.</Text>
          <TextArea value={notes} onChange={(e) => setNotes(e.target.value)} resize="vertical" minimumRows={12} />

          <Inline space="space.150" alignBlock="end">
            <Box xcss={{ width: '200px' }}>
              <Label labelFor="space">Confluence space key</Label>
              <Textfield id="space" value={spaceKey} placeholder="e.g. ENG" onChange={(e) => setSpaceKey(e.target.value)} />
            </Box>
            <Button appearance="primary" isDisabled={!spaceKey.trim() || !notes.trim() || publishing} onClick={publish}>
              {publishing ? 'Publishing…' : 'Publish to Confluence'}
            </Button>
          </Inline>
          {published && (
            <SectionMessage appearance="success" title="Published">
              <Link href={published.url} openNewTab>
                {published.title}
              </Link>
            </SectionMessage>
          )}
        </Stack>
      )}
    </Stack>
  );
};

ForgeReconciler.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
