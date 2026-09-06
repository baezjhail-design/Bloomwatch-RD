/**
 * Purpose: Merge conditional class names without Tailwind class conflicts.
 * Inputs:  Any number of clsx-compatible class values.
 * Outputs: A single deduplicated className string.
 */
import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}
