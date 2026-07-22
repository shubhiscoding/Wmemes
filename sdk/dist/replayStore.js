export function createInMemoryReplayStore() {
    const seen = new Set();
    return {
        has(key) {
            return seen.has(key);
        },
        add(key) {
            seen.add(key);
        }
    };
}
//# sourceMappingURL=replayStore.js.map