"""Sudoku module"""

# python imports
import argparse
import json
import logging
import time

# third party imports
import pygame

SOLARIZED_BASE03 = (0,43,54)
SOLARIZED_BASE02 = (7,54,66)
SOLARIZED_BASE01 = (88,110,117)
SOLARIZED_BASE00 = (101,123,131)
SOLARIZED_BASE0 = (131,148,150)
SOLARIZED_BASE1 = (147,161,161)
SOLARIZED_BASE2 = (238,232,213)
SOLARIZED_BASE3 = (253,246,227)
SOLARIZED_YELLOW = (181,137,0)
SOLARIZED_ORANGE = (203,75,22)
SOLARIZED_RED = (220,50,47)
SOLARIZED_MAGENTA = (211,54,130)
SOLARIZED_VIOLET = (108,113,196)
SOLARIZED_BLUE = (38,139,210)
SOLARIZED_CYAN = (42,161,152)
SOLARIZED_GREEN = (133,153,0)

CELL_THICKNESS = 3
GRID_THICKNESS = 7
AREA_THICKNESS = 3
SELECTED_THICKNESS = 3

CELL_WIDTH = 20
CELL_HEIGHT = 20
SUB_WIDTH = (CELL_WIDTH*3*3)+(CELL_THICKNESS*2)
SUB_HEIGHT = (CELL_HEIGHT*3*3)+(CELL_THICKNESS*2)

COL_WHITE = (255,255,255)
COL_LINE = SOLARIZED_BASE01
COL_BACK = SOLARIZED_BASE03
COL_BACK2 = SOLARIZED_BASE03
COL_TEXT0 = SOLARIZED_BASE2
COL_TEXT1 = SOLARIZED_BASE1
COL_TEXT2 = SOLARIZED_BLUE
COL_TEXT3 = SOLARIZED_GREEN
COL_CHECK = SOLARIZED_BASE02
COL_CHECKING = SOLARIZED_MAGENTA
COL_AREA = SOLARIZED_YELLOW

class SudokuConfigurationException(Exception):
    """Sudoku configuration exception"""

if CELL_THICKNESS%2 == 0:
    raise SudokuConfigurationException("CELL_THICKNESS must be odd")
if GRID_THICKNESS%2 == 0:
    raise SudokuConfigurationException("GRID_THICKNESS must be odd")

def get_left_for_cell_index(cell_x_index: int):
    """Calculate the left pixel for the cell x index."""
    return ((CELL_WIDTH*3*cell_x_index)+
            (cell_x_index*CELL_THICKNESS)+
            ((cell_x_index//3)*(GRID_THICKNESS-CELL_THICKNESS)))

def get_top_for_cell_index(cell_y_index: int):
    """Calculate the top pixel for the cell y index."""
    return ((CELL_HEIGHT*3*cell_y_index)+
            (cell_y_index*CELL_THICKNESS)+
            ((cell_y_index//3)*(GRID_THICKNESS-CELL_THICKNESS)))

def get_width():
    return (CELL_WIDTH*9*3)+(8*CELL_THICKNESS)+(2*(GRID_THICKNESS-CELL_THICKNESS))

def get_height():
    return (CELL_HEIGHT*9*3)+(8*CELL_THICKNESS)+(2*(GRID_THICKNESS-CELL_THICKNESS))

logging.basicConfig(level=logging.DEBUG)

class SudokuCellValueException(Exception):
    """Cell value is invalid"""
class SudokuRowCountException(Exception):
    """Row count is invalid"""
class SudokuColCountException(Exception):
    """Col count is invalid"""
class SudokuInvalidIndexException(Exception):
    """Cell index is invalid"""

class Cell:
    """A sudoku cell"""
    EMPTY_CELL = 0
    def __init__(self, value:int):
        self.__logger = logging.getLogger(self.__class__.__name__)
        if value < 0 or value > 9:
            raise SudokuCellValueException()
        if value == 0:
            self.__options = [ 1, 2, 3, 4, 5, 6, 7, 8, 9 ]
            self.__is_defined = False
        else:
            self.__options = [ value ]
            self.__is_defined = True
    def get(self) -> int:
        """Get the cell value"""
        if len(self.__options) == 1:
            return self.__options[0]
        return self.EMPTY_CELL
    def options(self) -> list[int]:
        """Get all options"""
        return self.__options
    def is_defined(self) -> bool:
        """Returns true if the cell was defined in the initial configuration"""
        return self.__is_defined
    def remove_option(self, value) -> bool:
        """Remove the cell option"""
        if value < 0 or value > 9:
            raise SudokuCellValueException()
        if value in self.__options:
            self.__options.remove(value)
            if len(self.__options) == 1:
                self.__logger.info("cell completed")
            return True
        return False

class Grid:
    """A sudoku grid"""
    def __init__(self, path:str):
        self.__logger = logging.getLogger(self.__class__.__name__)
        with open(path, 'r') as f:
            content = f.read()
        data = json.loads(content)
        if len(data) != 9:
            raise SudokuRowCountException()
        for row in data:
            if len(row) != 9:
                raise SudokuColCountException()
        self.__logger.debug(data)
        self.__cells = []
        for y in range(9):
            self.__cells.append([])
            for x in range(9):
                self.__cells[y].append(Cell(data[y][x]))
    def get(self, x:int, y:int) -> Cell:
        """Get the cell contents"""
        if x < 0 or x > 8 or y < 0 or y > 8:
            raise SudokuInvalidIndexException()
        return self.__cells[y][x]
    def remove_option(self, x:int, y:int, value:int) -> bool:
        """Remove the cell option"""
        if x < 0 or x > 8 or y < 0 or y > 8:
            raise SudokuInvalidIndexException()
        return self.__cells[y][x].remove_option(value)
    def incomplete_cells(self) -> int:
        """Returns number of incomplete cells"""
        incomplete_cells = 0
        for y in range(9):
            for x in range(9):
                if self.__cells[y][x].get() == Cell.EMPTY_CELL:
                    incomplete_cells += 1
        return incomplete_cells

class ConsoleRenderer:
    """Render the grid in the console"""
    def render(self, grid:Grid) -> None:
        """Render the grid"""
        for y in range(9):
            for x in range(9):
                print(grid.get(x, y).get(), end='')
            print("")
        print("")

class RowChecker:
    """Check sudoku rows"""
    def __init__(self):
        self.__logger = logging.getLogger(self.__class__.__name__)
        self.__row_index = 0
        self.__col_index = 0
        self.__loop_done = False
    def reset_loop(self) -> None:
        """Reset the loop done flag"""
        self.__loop_done = False
    def loop_done(self) -> bool:
        """Returns true if we have completed one loop"""
        return self.__loop_done
    def step(self, grid:Grid) -> None:
        """Execute one solve step"""
        self.__logger.info("Checking row %i", self.__row_index)
        # find complete cells in row
        complete_cell_values = []
        for x in range(9):
            val = grid.get(x, self.__row_index).get()
            if val != Cell.EMPTY_CELL:
                complete_cell_values.append(val)
        self.__logger.info("found %i completed cells: %s", len(complete_cell_values), complete_cell_values)
        if len(complete_cell_values) < 9:
            # loop through cells that aren't complete
            self.__logger.info("checking cell (%i,%i)", self.__col_index, self.__row_index)
            val = grid.get(self.__col_index, self.__row_index).get()
            if val == Cell.EMPTY_CELL:
                for complete_cell_value in complete_cell_values:
                    if grid.remove_option(self.__col_index, self.__row_index, complete_cell_value):
                        self.__logger.info("removed %i from cell", complete_cell_value)
            else:
                self.__logger.info("ignoring completed cell")
        else:
            self.__logger.info("all cells complete in row")
        self.__col_index += 1
        if self.__col_index >= 9:
            self.__col_index = 0
            self.__row_index += 1
            if self.__row_index >= 9:
                self.__row_index = 0
                self.__loop_done = True
    def examining(self) -> tuple[int]:
        """Get the cell currently being examined"""
        return (self.__col_index, self.__row_index)
    def checking_rects(self) -> list[tuple[int]]:
        """Get the rects for the areas being checked"""
        top = get_top_for_cell_index(self.__row_index)
        return [
            (0, top, get_width(), CELL_HEIGHT*3)
        ]

class ColChecker:
    """Check sudoku cols"""
    def __init__(self):
        self.__logger = logging.getLogger(self.__class__.__name__)
        self.__row_index = 0
        self.__col_index = 0
        self.__loop_done = False
    def reset_loop(self) -> None:
        """Reset the loop done flag"""
        self.__loop_done = False
    def loop_done(self) -> bool:
        """Returns true if we have completed one loop"""
        return self.__loop_done
    def step(self, grid:Grid) -> None:
        """Execute one solve step"""
        self.__logger.info("Checking col %i", self.__col_index)
        # find complete cells in col
        complete_cell_values = []
        for y in range(9):
            val = grid.get(self.__col_index, y).get()
            if val != Cell.EMPTY_CELL:
                complete_cell_values.append(val)
        self.__logger.info("found %i completed cells: %s", len(complete_cell_values), complete_cell_values)
        if len(complete_cell_values) < 9:
            # loop through cells that aren't complete
            self.__logger.info("checking cell (%i,%i)", self.__col_index, self.__row_index)
            val = grid.get(self.__col_index, self.__row_index).get()
            if val == Cell.EMPTY_CELL:
                for complete_cell_value in complete_cell_values:
                    if grid.remove_option(self.__col_index, self.__row_index, complete_cell_value):
                        self.__logger.info("removed %i from cell", complete_cell_value)
            else:
                self.__logger.info("ignoring completed cell")
        else:
            self.__logger.info("all cells complete in col")
        self.__row_index += 1
        if self.__row_index >= 9:
            self.__row_index = 0
            self.__col_index += 1
            if self.__col_index >= 9:
                self.__col_index = 0
                self.__loop_done = True
    def examining(self) -> tuple[int]:
        """Get the cell currently being examined"""
        return (self.__col_index, self.__row_index)
    def checking_rects(self) -> list[tuple[int]]:
        """Get the rects for the areas being checked"""
        left = get_top_for_cell_index(self.__col_index)
        return [
            (left, 0, CELL_WIDTH*3, get_height())
        ]

class BoxChecker:
    """Check sudoku boxes"""
    def __init__(self):
        self.__logger= logging.getLogger(self.__class__.__name__)
        self.__box_row_index = 0
        self.__box_col_index = 0
        self.__row_index = 0
        self.__col_index = 0
        self.__loop_done = False
    def reset_loop(self) -> None:
        """Reset the loop done flag"""
        self.__loop_done = False
    def loop_done(self) -> bool:
        """Returns true if we have completed one loop"""
        return self.__loop_done
    def step(self, grid:Grid) -> None:
        """Execute one solve step"""
        self.__logger.info("Checking box (%i,%i)", self.__box_col_index, self.__box_row_index)
        # find complete cells in box
        complete_cell_values = []
        for y in range(3):
            for x in range(3):
                global_x = (self.__box_col_index*3)+x
                global_y = (self.__box_row_index*3)+y
                val = grid.get(global_x, global_y).get()
                if val != Cell.EMPTY_CELL:
                    complete_cell_values.append(val)
        self.__logger.info("found %i completed cells: %s", len(complete_cell_values), complete_cell_values)
        if len(complete_cell_values) < 9:
            # loop through cells that aren't complete
            global_col = (self.__box_col_index*3)+self.__col_index
            global_row = (self.__box_row_index*3)+self.__row_index
            self.__logger.info("checking cell (%i,%i)", global_col, global_row)
            val = grid.get(global_col, global_row).get()
            if val == Cell.EMPTY_CELL:
                for complete_cell_value in complete_cell_values:
                    if grid.remove_option(global_col, global_row, complete_cell_value):
                        self.__logger.info("removed %i from cell", complete_cell_value)
            else:
                self.__logger.info("ignoring completed cell")
        else:
            self.__logger.info("all cells complete in box")
        self.__col_index += 1
        if self.__col_index >= 3:
            self.__col_index = 0
            self.__row_index += 1
            if self.__row_index >= 3:
                self.__row_index = 0
                self.__box_col_index += 1
                if self.__box_col_index >= 3:
                    self.__box_col_index = 0
                    self.__box_row_index += 1
                    if self.__box_row_index >= 3:
                        self.__box_row_index = 0
                        self.__loop_done = True
    def examining(self) -> tuple[int]:
        """Get the cell currently being examined"""
        global_col = (self.__box_col_index*3)+self.__col_index
        global_row = (self.__box_row_index*3)+self.__row_index
        return (global_col, global_row)
    def checking_rects(self) -> list[tuple[int]]:
        """Get the rects for the areas being checked"""
        global_col = (self.__box_col_index*3)
        global_row = (self.__box_row_index*3)
        left = get_top_for_cell_index(global_col)
        top = get_left_for_cell_index(global_row)
        return [
            (left, top, CELL_WIDTH*3*3, CELL_HEIGHT*3*3)
        ]

class Solver:
    """Sudoku solver"""
    def __init__(self, grid:Grid):
        self.__grid = grid
        self.__checkers = [
            RowChecker(),
            ColChecker(),
            BoxChecker()
        ]
        self.__current_checker_index = 0
    def __current_checker(self) -> any:
        return self.__checkers[self.__current_checker_index]
    def __next_checker(self) -> None:
        self.__current_checker().reset_loop()
        self.__current_checker_index += 1
        if self.__current_checker_index >= len(self.__checkers):
            self.__current_checker_index = 0
    def step(self):
        """Execute one solve step"""
        if self.__current_checker().loop_done():
            self.__next_checker()
        self.__current_checker().step(self.__grid)
    def get_grid(self) -> Grid:
        """Get the grid"""
        return self.__grid
    def currently_examining(self) -> tuple[int]:
        """Get the cell currently being examined"""
        return self.__current_checker().examining()
    def get_checking_rects(self) -> list[tuple[int]]:
        """Get the rects for the areas being checked"""
        return self.__current_checker().checking_rects()

class App:
    """Pygame Sudoku solver App"""
    def __init__(self, path:str, delay:float) -> None:
        self.__running = True
        self.__display_surf = None
        self.__time = time.time()
        self.__counter = 0
        self.__delay = delay
        self.__size = (get_width(), get_height())
        self.__steps = 0

        self.__grid = Grid(path)
        self.__solver = Solver(self.__grid)
    def on_init(self) -> bool:
        """Initialise solver."""
        pygame.init()
        pygame.display.set_caption("Sudoku")
        self.__display_surf = pygame.display.set_mode(self.__size, pygame.HWSURFACE | pygame.DOUBLEBUF)
        self.__running = True
        #self.font = pygame.font.SysFont('courier.ttf', 72)
        font_name = pygame.font.get_default_font()
        logging.info("System font: %s", font_name)
        self.font_s = pygame.font.SysFont(None, 22)
        self.font_l = pygame.font.SysFont(None, 66)
        return True
    def on_event(self, event: pygame.event.Event) -> None:
        """Process the pygame events."""
        if event.type == pygame.QUIT:
            self.__running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == 27:
                self.__running = False
        else:
            logging.debug(event)
    def on_loop(self, elapsed: float) -> None:
        """WHen delay has elapsed execute a single solve step"""
        self.__counter += elapsed
        if self.__counter > self.__delay:
            if self.__solver.get_grid().incomplete_cells() > 0:
                logging.info("tick")
                self.__counter = 0
                print(f"step {self.__steps} (incomplete {self.__solver.get_grid().incomplete_cells()})")
                self.__solver.step()
                self.__steps += 1
    def on_render(self) -> None:
        """Render the game."""
        self.__display_surf.fill(COL_WHITE)
        self.__render_cell_backgrounds()
        self.__render_grid_lines()
        self.__render_numbers()
        self.__render_examining()
        self.__render_checking_area()
        pygame.display.update()
    def __render_cell_backgrounds(self):
        for row in range(0, 9):
            for col in range(0, 9):
                self.__render_cell_background(row, col)
    def __render_cell_background(self, row: int, col: int) -> None:
        if self.__solver.get_grid().get(col, row).get() != Cell.EMPTY_CELL:
            colour = COL_BACK
        else:
            colour = COL_BACK2
        left = get_left_for_cell_index(col)
        top = get_top_for_cell_index(row)
        width = CELL_WIDTH*3
        height = CELL_HEIGHT*3
        pygame.draw.rect(self.__display_surf, colour, (left, top, width, height), 0)
    def __render_numbers(self) -> None:
        for row in range(0, 9):
            for col in range(0, 9):
                self.__render_number(row, col)
    def __render_number(self, row: int, col: int) -> None:
        left = get_left_for_cell_index(col)
        top = get_top_for_cell_index(row)
        if self.__solver.get_grid().get(col, row).get() != Cell.EMPTY_CELL:
            left += 15
            top += 10
            colour = COL_TEXT1
            if self.__solver.get_grid().get(col, row).is_defined():
                colour = COL_TEXT0
            img = self.font_l.render(str(self.__solver.get_grid().get(col, row).get()), True, colour)
            self.__display_surf.blit(img, (left, top))
        else:
            left += 5
            top += 4
            count = 1
            for subrow in range(0, 3):
                for subcol in range(0, 3):
                    colour = COL_TEXT2
                    #if self._checkers[self._checking].is_cell(row, col):
                    #    colour = COL_TEXT3
                    num_text = str(count if count in self.__solver.get_grid().get(col, row).options() else ' ')
                    img = self.font_s.render(num_text, True, colour)
                    img_left = left+(subcol*CELL_WIDTH)
                    img_top = top+(subrow*CELL_HEIGHT)
                    self.__display_surf.blit(img, (img_left, img_top))
                    count+=1
    def __render_examining(self) -> None:
        (col, row) = self.__solver.currently_examining()
        left = get_left_for_cell_index(col)
        top = get_top_for_cell_index(row)
        width = CELL_WIDTH*3
        height = CELL_HEIGHT*3
        pygame.draw.rect(self.__display_surf,
                         COL_CHECKING,
                         (left+2, top+2, width-4, height-4),
                         SELECTED_THICKNESS)
        
    def __render_checking_area(self) -> None:
        rects = self.__solver.get_checking_rects()
        for rect in rects:
            pygame.draw.rect(self.__display_surf,
                        COL_AREA,
                        rect,
                        AREA_THICKNESS)
    def __render_grid_lines(self) -> None:
        right = (CELL_WIDTH*9*3)+(8*CELL_THICKNESS)+(2*(GRID_THICKNESS-CELL_THICKNESS))
        bottom = (CELL_HEIGHT*3*9)+(8*CELL_THICKNESS)+(2*(GRID_THICKNESS-CELL_THICKNESS))
        for row in range(1, 9):
            v_thickness = GRID_THICKNESS if row % 3 == 0 else CELL_THICKNESS
            v_line = get_top_for_cell_index(row)-(v_thickness//2)-1
            pygame.draw.line(self.__display_surf, COL_LINE, (0,v_line), (right,v_line), v_thickness)
            for col in range(1, 9):
                h_thickness = GRID_THICKNESS if col % 3 == 0 else CELL_THICKNESS
                h_line = get_left_for_cell_index(col)-(h_thickness//2)-1
                pygame.draw.line(self.__display_surf,
                                 COL_LINE,
                                (h_line, 0),
                                (h_line,bottom),
                                h_thickness)
    def on_cleanup(self) -> None:
        """Cleanup."""
        pygame.quit()
    def on_execute(self) -> None:
        """Execute application."""
        if not self.on_init():
            self.__running = False
        while self.__running:
            current = time.time()
            elapsed = current - self.__time
            self.__time = current
            for event in pygame.event.get():
                self.on_event(event)
            self.on_loop(elapsed)
            self.on_render()
        self.on_cleanup()

if __name__ == '__main__':
    loglevels = [
        'DEBUG',
        'INFO',
        'WARNING',
        'ERROR',
        'CRITICAL'
    ]

    parser = argparse.ArgumentParser(description='solve sudoku')
    parser.add_argument('file_path')
    parser.add_argument('-d',
                        '--delay',
                        type=float,
                        required=False,
                        default=1.0,
                        dest='delay')
    parser.add_argument('-l',
                        '--logging',
                        type=str,
                        required=False,
                        default='INFO',
                        dest='logging',
                        choices=loglevels)
    args = parser.parse_args()

    loglevel = getattr(logging, args.logging, None)
    logging.basicConfig(level=loglevel, format='%(asctime)s %(levelname)s %(name)s %(message)s')

    a = App(args.file_path, args.delay)
    a.on_execute()
