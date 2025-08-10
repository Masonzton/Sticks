from enum import Enum
from typing import Tuple, List, Set, Dict, Optional

VISUALIZE_TREE = False
PLAY_AGAINST_ROBOT = True
ROBOT_GOES_FIRST = False
STARTING_HAND = (1, 1, 1, 1)

if VISUALIZE_TREE:
    from pyvis.network import Network

START_NODE_COLOR = "#0000FF"  # blue
WINNING_COLOR = "#00FF00"  # green
LOSING_COLOR = "#FF0000"  # red
DRAW_COLOR = "#808080"  # gray

State_T = Tuple[int, int, int, int]


def attack(x: int, y: int) -> int:
    """Return the result of one hand attacking another one"""
    total = x + y
    assert x != 0
    assert y != 0
    if total >= 5:
        return 0
    else:
        return total


def get_splits(x: int, y: int) -> Tuple[Tuple[int, int], ...]:
    """Return the different ways that these two hands can be split"""
    total = x + y
    og = sort_hand((x, y))
    combs: Set[Tuple[int, int]] = set()
    for a in range(5):
        b = total - a
        if b < 0 or b > 4:
            continue
        comb = sort_hand((a, b))
        if comb == og:
            continue
        combs.add(comb)
    return tuple(combs)


class Outcome(Enum):
    WIN = "WINNING"
    LOSS = "LOSING"


class Node:
    def __init__(self, state: State_T):
        self.state: State_T = state
        self.children: List["Node"] = []
        self.parents: List["Node"] = []
        self.outcome: Optional[Outcome] = None
        self.distance_from_outcome: Optional[int] = None


to_visit: List[Node] = []
state_to_node: Dict[State_T, Node] = dict()


def sort_state(state: State_T) -> State_T:
    a, b, c, d = state
    p1 = sorted((a, b), reverse=True)
    p2 = sorted((c, d), reverse=True)
    return tuple(p1 + p2)


def sort_hand(hand: Tuple[int, int]) -> Tuple[int, int]:
    return tuple(sorted(hand, reverse=True))


def get_outcome(state: State_T) -> Optional[Outcome]:
    a, b, c, d = state
    if c == 0 and d == 0:
        return Outcome.WIN
    if a == 0 and b == 0:
        return Outcome.LOSS
    return None


def validate_state(state: State_T):
    for i in state:
        assert i >= 0 and i <= 4, f"state: {state} is invalid"


def get_best_move(node: Node) -> Node:
    best_node = None
    for child in node.children:
        if best_node is None:
            best_node = child
            continue

        # first pick losing nodes
        if child.outcome == Outcome.LOSS:
            assert child.distance_from_outcome is not None

            # chose this node if we are not looking at a winner right now
            if best_node.outcome != Outcome.LOSS:
                best_node = child

            if best_node.outcome == Outcome.LOSS:
                assert best_node.distance_from_outcome is not None
                if child.distance_from_outcome < best_node.distance_from_outcome:
                    best_node = child
        # next pick any draw or undetermined node
        elif child.outcome is None:
            # this is better than a win, but really doesn't matter all that much
            if best_node.outcome == Outcome.WIN:
                best_node = child

        elif child.outcome == Outcome.WIN:
            # only choose this if the best is already a win
            if best_node.outcome == Outcome.WIN:
                # chose whichever one is the furthest away
                assert best_node.distance_from_outcome is not None
                assert child.distance_from_outcome is not None
                if child.distance_from_outcome > best_node.distance_from_outcome:
                    best_node = child
    assert best_node is not None
    return best_node


def prop_outcome_up(node: Node):
    if len(node.children) == 0:
        # this is a terminal node with no children
        return

    previous_outcome = node.outcome
    previous_distance = node.distance_from_outcome

    best_node = get_best_move(node)
    if best_node.outcome == Outcome.LOSS:
        assert best_node.distance_from_outcome is not None
        node.outcome = Outcome.WIN
        node.distance_from_outcome = best_node.distance_from_outcome + 1
    elif best_node.outcome is None:
        pass
    elif best_node.outcome == Outcome.WIN:
        assert best_node.distance_from_outcome is not None
        node.outcome = Outcome.LOSS
        node.distance_from_outcome = best_node.distance_from_outcome + 1

    if (
        node.outcome != previous_outcome
        or previous_distance != node.distance_from_outcome
    ):
        for parent in node.parents:
            prop_outcome_up(parent)


def print_best_game(node: Node):
    current_node = node
    while current_node.children:
        print(f"{current_node.state}: {current_node.outcome} in {current_node.distance_from_outcome}")
        current_node = get_best_move(current_node)

    print(f"{current_node.state}: {current_node.outcome} in {current_node.distance_from_outcome}")


def play_against_perfect(start_state: State_T, machine_plays_first: bool):
    current_node = state_to_node[start_state]
    machine_turn = machine_plays_first
    print(
        "Playing against perfect robot please enter next state in the form a,b,c,d. "
        "Where a,b is your opponents hands in order after your turn and c,d if your hands in order. "
    )

    while get_outcome(current_node.state) is None:
        print(f"Current State: {current_node.state} is {current_node.outcome} in {current_node.distance_from_outcome} moves")
        if machine_turn:
            current_node = get_best_move(current_node)
            machine_turn = machine_turn ^ True
            print("")
        else:
            asked_state = tuple(
                [int(x.strip()) for x in input("Input next state: ").split(",")]
            )
            # validate the state
            option_states: List[State_T] = []
            for child in current_node.children:
                if child.state == asked_state:
                    current_node = state_to_node[child.state]
                    machine_turn = machine_turn ^ True
                    break
                option_states.append(child.state)
            else:
                print(f"Did not find {asked_state} in potential next states. Options are {option_states}")


def populate_game_tree():
    og = Node(STARTING_HAND)
    to_visit.append(og)
    state_to_node[STARTING_HAND] = og
    explored = 0
    while to_visit:
        current_node = to_visit.pop()
        explored += 1
        assert (
            current_node.state in state_to_node
        ), f"{current_node.state} not in lookup"
        validate_state(current_node.state)

        # enumerate all children
        children_state: Set[State_T] = set()

        a, b, c, d = current_node.state

        if c != 0 and a != 0:
            children_state.add(sort_state((attack(c, a), d, a, b)))
        if c != 0 and b != 0:
            children_state.add(sort_state((attack(c, b), d, a, b)))
        # a or b hits d
        if d != 0 and a != 0:
            children_state.add(sort_state((c, attack(d, a), a, b)))
        if d != 0 and b != 0:
            children_state.add(sort_state((c, attack(d, b), a, b)))
        # a and b split in some way
        for a_prime, b_prime in get_splits(a, b):
            children_state.add(sort_state((c, d, a_prime, b_prime)))

        for child_state in children_state:
            child_node = state_to_node.get(child_state, None)
            if child_node is not None:
                # state is already explored keep going
                pass
            else:
                # check if the state is winning or loosing
                # let's create a node for this state
                child_node = Node(child_state)
                child_node.outcome = get_outcome(child_node.state)
                if child_node.outcome is not None:
                    child_node.distance_from_outcome = 0
                to_visit.append(child_node)
                assert child_node.state not in state_to_node
                state_to_node[child_state] = child_node
            current_node.children.append(child_node)
            child_node.parents.append(current_node)

        # if the state is changing back prop it up
        prop_outcome_up(current_node)

    assert (
        state_to_node[(1, 0, 3, 2)].outcome == Outcome.LOSS
    ), "unexpected outcome for this state, this may vary for different variants"
    assert (
        state_to_node[(3, 2, 1, 0)].outcome == Outcome.WIN
    ), "unexpected outcome for this state, this may vary for different variants"

    print(f"Number of states explored: {explored}")
    outcome_start = state_to_node[STARTING_HAND].outcome
    outcome_str = outcome_start.value if outcome_start is not None else "a Draw"
    print(f"Starting hand {STARTING_HAND} is {outcome_str}")


def visualize_tree(pruned_tree: bool):
    net = Network(directed=True, layout=True)
    net.options.layout.hierarchical.sortMethod = "directed"

    start_node = state_to_node[STARTING_HAND]
    net.add_node(str(start_node.state), color=START_NODE_COLOR)

    assert len(to_visit) == 0

    to_visit.append(start_node)
    visited: Set[State_T] = {start_node.state}

    while to_visit:
        current_node = to_visit.pop()
        if current_node.outcome == Outcome.WIN:
            best_node = get_best_move(current_node)
        else:
            best_node = None

        for child in current_node.children:
            # don't enumerate if this isn't a sensible move

            if pruned_tree:
                # if winning just pick the best option
                if best_node is not None and child != best_node:
                    # skip if not equal to the best not
                    continue

                # special case, don't really care about states where person has a 1,0
                a, b, c, d = child.state
                if a == 1 and b == 0:
                    continue

                # let's ignore trivial endings with a simple hit to win
                if d == 0 and attack(a, c) == 0:
                    continue

                if a == 0 and b == 0:
                    continue

            if child.state not in visited:
                visited.add(child.state)
                to_visit.append(child)
                if child.outcome == Outcome.WIN:
                    color = WINNING_COLOR
                elif child.outcome == Outcome.LOSS:
                    color = LOSING_COLOR
                else:
                    color = DRAW_COLOR
                net.add_node(str(child.state), color=color)
            net.add_edge(
                str(current_node.state), str(child.state), physics=False, smooth=False
            )

    # useful if you want to play with graph settings
    # net.show_buttons()
    if pruned_tree:
        net.write_html("pruned_game_tree.html")
    else:
        net.write_html("full_game_tree.html")


def main():
    populate_game_tree()
    if VISUALIZE_TREE:
        visualize_tree(pruned_tree=True)
        visualize_tree(pruned_tree=False)
    if PLAY_AGAINST_ROBOT:
        play_against_perfect(
            start_state=STARTING_HAND, machine_plays_first=ROBOT_GOES_FIRST
        )


if __name__ == "__main__":
    main()
