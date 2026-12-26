// What the notebook uses from CodeMirror 6 (src/js/47_md_editor.js). How to rebuild: docs/development.md, "The writing box".
export {EditorState, Transaction, Compartment, Annotation} from "@codemirror/state";
export {EditorView, Decoration, ViewPlugin, WidgetType, keymap, placeholder} from "@codemirror/view";
export {history, historyKeymap, standardKeymap, undo, redo, indentMore, indentLess} from "@codemirror/commands";
export {syntaxTree, Language, indentUnit} from "@codemirror/language";
export {markdownLanguage, insertNewlineContinueMarkupCommand} from "@codemirror/lang-markdown";
