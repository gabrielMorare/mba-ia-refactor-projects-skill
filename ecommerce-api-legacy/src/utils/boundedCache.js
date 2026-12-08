// Cache em memória com limite de entradas (descarta a mais antiga). Cada instância tem dono.
class BoundedCache {
    constructor(maxEntries) {
        this.maxEntries = maxEntries;
        this.entries = new Map();
    }

    set(key, value) {
        this.entries.delete(key);
        this.entries.set(key, value);
        if (this.entries.size > this.maxEntries) {
            const oldestKey = this.entries.keys().next().value;
            this.entries.delete(oldestKey);
        }
    }

    get(key) {
        return this.entries.get(key);
    }
}

module.exports = BoundedCache;
