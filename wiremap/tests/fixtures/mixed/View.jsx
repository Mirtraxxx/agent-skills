import { clamp as bound } from "./math";
export function View(n) {
    return <span>{bound(n)}</span>;
}
