<script lang="ts">
	interface Props {
		md: string;
	}
	let { md }: Props = $props();

	type Block = { type: 'p' | 'ul'; items: string[] };

	function parseBlocks(text: string): Block[] {
		if (!text) return [];
		const blocks: Block[] = [];
		const chunks = text.split(/\n{2,}/);
		for (const c of chunks) {
			const lines = c.split('\n');
			const isList = lines.every((l) => /^\s*[-*]\s+/.test(l));
			if (isList)
				blocks.push({ type: 'ul', items: lines.map((l) => l.replace(/^\s*[-*]\s+/, '')) });
			else blocks.push({ type: 'p', items: [c] });
		}
		return blocks;
	}

	type Token =
		| { kind: 'text'; value: string }
		| { kind: 'strong'; value: string }
		| { kind: 'em'; value: string };

	function inline(s: string): Token[] {
		const out: Token[] = [];
		let rest = s;
		const re = /(\*\*([^*]+)\*\*|\*([^*]+)\*)/;
		while (true) {
			const m = rest.match(re);
			if (!m) {
				if (rest) out.push({ kind: 'text', value: rest });
				break;
			}
			if (m.index! > 0) out.push({ kind: 'text', value: rest.slice(0, m.index) });
			if (m[2]) out.push({ kind: 'strong', value: m[2] });
			else out.push({ kind: 'em', value: m[3] });
			rest = rest.slice(m.index! + m[0].length);
		}
		return out;
	}

	const blocks = $derived(parseBlocks(md));
</script>

{#each blocks as b, i (i)}
	{#if b.type === 'ul'}
		<ul>
			{#each b.items as line, li (li)}
				<li>
					{#each inline(line) as tok, ti (ti)}
						{#if tok.kind === 'strong'}<strong>{tok.value}</strong>
						{:else if tok.kind === 'em'}<em>{tok.value}</em>
						{:else}{tok.value}{/if}
					{/each}
				</li>
			{/each}
		</ul>
	{:else}
		<p>
			{#each inline(b.items[0]) as tok, ti (ti)}
				{#if tok.kind === 'strong'}<strong>{tok.value}</strong>
				{:else if tok.kind === 'em'}<em>{tok.value}</em>
				{:else}{tok.value}{/if}
			{/each}
		</p>
	{/if}
{/each}
