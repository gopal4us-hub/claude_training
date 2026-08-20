export function isSyntheticEntity(name: string | null | undefined): boolean {
  return !!name && name.toUpperCase().includes("SYNTHETIC");
}

export function anyEntitySynthetic(entities: (string | null | undefined)[]): boolean {
  return entities.some(isSyntheticEntity);
}
