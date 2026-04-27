<script lang="ts">
	interface Props {
		md: string;
	}
	let { md }: Props = $props();

	type Block =
		| { type: 'p'; text: string }
		| { type: 'heading'; level: 2 | 3 | 4; text: string }
		| { type: 'ul'; items: string[] };

	function parseBlocks(text: string): Block[] {
		if (!text) return [];
		const blocks: Block[] = [];
		let paragraph: string[] = [];
		let list: string[] = [];

		function flushParagraph() {
			if (!paragraph.length) return;
			blocks.push({ type: 'p', text: paragraph.join(' ') });
			paragraph = [];
		}

		function flushList() {
			if (!list.length) return;
			blocks.push({ type: 'ul', items: list });
			list = [];
		}

		for (const rawLine of text.split('\n')) {
			const line = rawLine.trim();

			if (!line) {
				flushParagraph();
				flushList();
				continue;
			}

			const heading = line.match(/^(#{2,4})\s+(.+)$/);
			if (heading) {
				flushParagraph();
				flushList();
				blocks.push({
					type: 'heading',
					level: Math.min(heading[1].length, 4) as 2 | 3 | 4,
					text: heading[2]
				});
				continue;
			}

			const listItem = line.match(/^[-*]\s+(.+)$/);
			if (listItem) {
				flushParagraph();
				list.push(listItem[1]);
				continue;
			}

			flushList();
			paragraph.push(line);
		}

		flushParagraph();
		flushList();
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
	{:else if b.type === 'heading'}
		<svelte:element this={`h${b.level}`}>
			{#each inline(b.text) as tok, ti (ti)}
				{#if tok.kind === 'strong'}<strong>{tok.value}</strong>
				{:else if tok.kind === 'em'}<em>{tok.value}</em>
				{:else}{tok.value}{/if}
			{/each}
		</svelte:element>
	{:else}
		<p>
			{#each inline(b.text) as tok, ti (ti)}
				{#if tok.kind === 'strong'}<strong>{tok.value}</strong>
				{:else if tok.kind === 'em'}<em>{tok.value}</em>
				{:else}{tok.value}{/if}
			{/each}
		</p>
	{/if}
{/each}
