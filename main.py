#!/usr/bin/env python3

import sys
import curses
import os
from typing import List, Tuple


class PathExplorer:
    def __init__(self, paths: List[str]):
        self.paths = paths
        self.current_line = 0
        self.depth = 0
        self.top_line = 0

    def get_path_components(self, path: str) -> List[str]:
        """Split path into components, filtering out empty strings"""
        return [comp for comp in path.split('/') if comp]

    def get_prefix_at_depth(self, path: str, depth: int) -> str:
        """Get path prefix up to specified depth"""
        components = self.get_path_components(path)
        if depth == 0:
            return ""
        prefix_components = components[:min(depth, len(components))]
        return '/' + '/'.join(prefix_components) if prefix_components else ""

    def find_lines_with_prefix(self, prefix: str) -> List[int]:
        """Find all line indices that start with the given prefix"""
        if not prefix:
            return list(range(len(self.paths)))

        matching_lines = []
        for i, path in enumerate(self.paths):
            if path.startswith(prefix):
                matching_lines.append(i)
        return matching_lines

    def move_up(self):
        """Move up one line in the list"""
        if self.current_line > 0:
            self.current_line -= 1

    def move_down(self):
        """Move down one line in the list"""
        if self.current_line < len(self.paths) - 1:
            self.current_line += 1

    def jump_to_first_with_prefix(self):
        """Jump to first line with current prefix"""
        current_path = self.paths[self.current_line]
        prefix = self.get_prefix_at_depth(current_path, self.depth)
        matching_lines = self.find_lines_with_prefix(prefix)
        if matching_lines:
            self.current_line = matching_lines[0]

    def jump_to_last_with_prefix(self):
        """Jump to last line with current prefix"""
        current_path = self.paths[self.current_line]
        prefix = self.get_prefix_at_depth(current_path, self.depth)
        matching_lines = self.find_lines_with_prefix(prefix)
        if matching_lines:
            self.current_line = matching_lines[-1]

    def increase_depth(self):
        """Increase path prefix depth"""
        current_path = self.paths[self.current_line]
        max_depth = len(self.get_path_components(current_path))
        if self.depth < max_depth:
            self.depth += 1

    def decrease_depth(self):
        """Decrease path prefix depth"""
        if self.depth > 0:
            self.depth -= 1

    def format_path_for_display(self, path: str, is_current: bool, screen_width: int) -> str:
        """Format path for display with bold prefix and highlighting"""
        if len(path) > screen_width - 2:
            path = "..." + path[-(screen_width-5):]

        if self.depth > 0:
            prefix = self.get_prefix_at_depth(path, self.depth)
            if path.startswith(prefix) and prefix:
                bold_part = prefix
                regular_part = path[len(prefix):]
                return (bold_part, regular_part, is_current)

        return (path, "", is_current)

    def update_scroll(self, screen_height: int):
        """Update scroll position to keep current line visible"""
        if self.current_line < self.top_line:
            self.top_line = self.current_line
        elif self.current_line >= self.top_line + screen_height - 2:
            self.top_line = self.current_line - screen_height + 3

        self.top_line = max(0, self.top_line)

    def run(self, stdscr):
        """Main application loop"""
        curses.curs_set(0)  # Hide cursor
        stdscr.clear()

        # Initialize color pairs
        curses.start_color()
        curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_WHITE)  # Highlight
        curses.init_pair(2, curses.COLOR_WHITE, curses.COLOR_BLACK)  # Bold text

        while True:
            stdscr.clear()
            screen_height, screen_width = stdscr.getmaxyx()

            # Update scroll position
            self.update_scroll(screen_height)

            # Display paths
            for i in range(min(len(self.paths) - self.top_line, screen_height - 1)):
                line_idx = self.top_line + i
                if line_idx >= len(self.paths):
                    break

                path = self.paths[line_idx]
                is_current = (line_idx == self.current_line)

                display_data = self.format_path_for_display(path, is_current, screen_width)

                if isinstance(display_data, tuple) and len(display_data) == 3:
                    bold_part, regular_part, is_highlighted = display_data

                    y_pos = i
                    x_pos = 0

                    if is_highlighted:
                        stdscr.attron(curses.color_pair(1))

                    # Display bold part
                    if bold_part:
                        stdscr.attron(curses.A_BOLD)
                        stdscr.addstr(y_pos, x_pos, bold_part)
                        stdscr.attroff(curses.A_BOLD)
                        x_pos += len(bold_part)

                    # Display regular part
                    if regular_part:
                        stdscr.addstr(y_pos, x_pos, regular_part)

                    if is_highlighted:
                        stdscr.attroff(curses.color_pair(1))
                else:
                    # Fallback for simple string display
                    if is_current:
                        stdscr.attron(curses.color_pair(1))
                    stdscr.addstr(i, 0, path[:screen_width-1])
                    if is_current:
                        stdscr.attroff(curses.color_pair(1))

            # Display status line
            current_path = self.paths[self.current_line]
            prefix = self.get_prefix_at_depth(current_path, self.depth)
            status = f"Depth: {self.depth} | Prefix: {prefix if prefix else '(root)'} | Line: {self.current_line + 1}/{len(self.paths)}"
            if len(status) > screen_width - 1:
                status = status[:screen_width-4] + "..."
            stdscr.addstr(screen_height - 1, 0, status)

            stdscr.refresh()

            # Handle input
            key = stdscr.getch()

            if key == ord('q') or key == 27:  # q or ESC to quit
                break
            elif key == ord('j') or key == curses.KEY_DOWN:
                self.move_down()
            elif key == ord('k') or key == curses.KEY_UP:
                self.move_up()
            elif key == ord('J'):  # Shift+j - jump to last with prefix
                self.jump_to_last_with_prefix()
            elif key == ord('K'):  # Shift+k - jump to first with prefix
                self.jump_to_first_with_prefix()
            elif key == ord('l') or key == curses.KEY_RIGHT:
                self.increase_depth()
            elif key == ord('h') or key == curses.KEY_LEFT:
                self.decrease_depth()


def main():
    if len(sys.argv) != 2:
        print("Usage: python main.py <file_path>")
        sys.exit(1)

    file_path = sys.argv[1]

    if not os.path.exists(file_path):
        print(f"Error: File '{file_path}' not found.")
        sys.exit(1)

    try:
        with open(file_path, 'r') as f:
            paths = []
            for line in f:
                line = line.strip()
                if line:
                    # Strip leading "- " prefix (markdown list format)
                    if line.startswith('- '):
                        line = line[2:]
                    paths.append(line)
    except Exception as e:
        print(f"Error reading file: {e}")
        sys.exit(1)

    if not paths:
        print("Error: File is empty or contains no valid paths.")
        sys.exit(1)

    explorer = PathExplorer(paths)
    curses.wrapper(explorer.run)


if __name__ == "__main__":
    main()
