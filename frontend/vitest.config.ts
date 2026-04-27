import { fileURLToPath, URL } from 'node:url';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { svelteTesting } from '@testing-library/svelte/vite';
import { defineConfig } from 'vitest/config';

export default defineConfig({
	plugins: [svelte(), svelteTesting()],
	resolve: {
		alias: {
			$lib: fileURLToPath(new URL('./src/lib', import.meta.url)),
			$app: fileURLToPath(new URL('./src/test/app-stub', import.meta.url)),
			'$env/dynamic/public': fileURLToPath(new URL('./src/test/env-stub.ts', import.meta.url))
		},
		conditions: process.env.VITEST ? ['browser'] : []
	},
	test: {
		environment: 'jsdom',
		globals: true,
		setupFiles: ['./src/test/setup.ts'],
		include: ['src/**/*.{test,spec}.{ts,js}'],
		clearMocks: true,
		restoreMocks: true
	}
});
