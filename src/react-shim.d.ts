/* Minimal local React declarations used only when @types/react is unavailable. */
declare namespace JSX {
  interface Element {}
  interface IntrinsicElements { [elementName: string]: any }
}

declare module 'react' {
  export interface CSSProperties { [property: string]: string | number | undefined }
  export interface ChangeEvent<T = Element> { target: T; currentTarget: T }
  export interface KeyboardEvent<T = Element> { key: string; target: T; currentTarget: T }
  export interface MouseEvent<T = Element> { target: EventTarget; currentTarget: T }
  export interface SyntheticEvent<T = Element> { target: T; currentTarget: T; preventDefault(): void }
  export type SetStateAction<S> = S | ((previous: S) => S);
  export type Dispatch<A> = (value: A) => void;
  export function useState<S>(initial: S | (() => S)): [S, Dispatch<SetStateAction<S>>];
  export function useEffect(effect: () => void | (() => void), dependencies?: readonly unknown[]): void;
  export function useRef<T>(initialValue: T): { current: T };
  export const StrictMode: (props: { children?: unknown }) => JSX.Element;
}

declare namespace React {
  type ChangeEvent<T = Element> = import('react').ChangeEvent<T>;
  type KeyboardEvent<T = Element> = import('react').KeyboardEvent<T>;
  type MouseEvent<T = Element> = import('react').MouseEvent<T>;
}

declare namespace JSX {
  interface DOMAttributes<T> {
    onChange?: (event: import('react').ChangeEvent<T>) => void;
    onKeyDown?: (event: import('react').KeyboardEvent<T>) => void;
    onMouseDown?: (event: import('react').MouseEvent<T>) => void;
    onClick?: (event: import('react').MouseEvent<T>) => void;
  }
  interface IntrinsicElements {
    input: DOMAttributes<HTMLInputElement> & { [property: string]: unknown };
    select: DOMAttributes<HTMLSelectElement> & { [property: string]: unknown };
    button: DOMAttributes<HTMLButtonElement> & { [property: string]: unknown };
    div: DOMAttributes<HTMLDivElement> & { [property: string]: unknown };
    [elementName: string]: any;
  }
}

declare module 'react/jsx-runtime' {
  export function jsx(type: unknown, props: unknown, key?: string): JSX.Element;
  export function jsxs(type: unknown, props: unknown, key?: string): JSX.Element;
  export const Fragment: unknown;
}

declare module 'react-dom/client' {
  export function createRoot(container: Element | DocumentFragment): { render(children: unknown): void };
}

declare module '*.css' { const css: string; export default css }
