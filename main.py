from enum import Enum
from typing import Tuple, List, Set, Dict, Optional

State_T = Tuple[int, int, int, int]

class Outcome(Enum):
    WIN = "WIN"
    LOSS = "LOSS"

class Node():
    def __init__(self, state: State_T):
        self.state : State_T = state
        self.children: List['Node'] = []
        self.parents : List['Node']= []
        self.outcome : Optional[Outcome]= None
        self.distance_from_outcome : Optional[int] = None


to_visit : List[Node] = []
state_to_node : Dict[State_T, Node] = dict()

def sort_state(state: State_T) -> State_T:
    a,b,c,d = state
    p1 = sorted((a,b), reverse=True)
    p2 = sorted((c,d), reverse=True)
    return tuple(p1 + p2)

def sort_hand(hand: Tuple[int, int]) -> Tuple[int, int]:
    return tuple(sorted(hand, reverse=True))

def get_splits(x: int, y: int) -> Tuple[Tuple[int, int],...]:
    total = x+y
    og = sort_hand((x,y))
    combs : Set[Tuple[int, int]]= set()
    for a in range(5):
        b = total - a
        if b < 0 or b > 4:
            continue
        comb = sort_hand((a,b))
        if comb == og:
            continue
        combs.add(comb)
    return tuple(combs)

def get_outcome(state: State_T) -> Optional[Outcome]:
    a,b,c,d = state
    if c == 0 and d == 0:
        return Outcome.WIN
    if a == 0 and b == 0:
        return Outcome.LOSS
    return None

def validate_state(state: State_T):
    for i in state:
        if not( i >= 0 and i<=4):
            print(state)
            assert False

def attack(x: int, y:int) -> int:
    total = x+y
    assert x != 0
    assert y != 0
    if total >= 5:
        return 0
    else:
        return total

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
        # TODO: this seems special casey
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
    
    if node.outcome != previous_outcome or previous_distance != node.distance_from_outcome:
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

    while get_outcome(current_node.state) is None:
        print(f"Current State: {current_node.state} is {current_node.outcome} in {current_node.distance_from_outcome} moves")
        if machine_turn:
            current_node = get_best_move(current_node)
            machine_turn = machine_turn ^ True
            print("")
        else:
            asked_state = tuple([int(x.strip()) for x in input("Input next state: ").split(",")])
            # validate the state
            option_states : List[State_T] = []
            for child in current_node.children:
                if child.state == asked_state:
                    current_node = state_to_node[child.state]
                    machine_turn = machine_turn ^ True
                    break
                option_states.append(child.state)
            else:
                print(f"Did not find {asked_state} in children nodes. Options are {option_states}")

def main():
    starting_hand = (1,1,1,1)
    og = Node(starting_hand)
    to_visit.append(og)
    state_to_node[starting_hand] = og
    explored = 0
    while to_visit:
        current_node = to_visit.pop()
        explored += 1
        assert current_node.state in state_to_node, f"{current_node.state} not in lookup"
        validate_state(current_node.state)

        # enumerate all children
        children_state: Set[State_T] = set()

        a, b, c, d = current_node.state

        if c != 0 and a != 0:
            children_state.add(sort_state((attack(c,a),d,a,b)))
        if c != 0 and b != 0:
            children_state.add(sort_state((attack(c,b),d,a,b)))
        # a or b hits d
        if d != 0 and a != 0:
            children_state.add(sort_state((c,attack(d,a),a,b)))
        if d != 0 and b != 0:
            children_state.add(sort_state((c,attack(d,b),a,b)))
        # a and b split in some way
        for a_prime,b_prime in get_splits(a, b):
            children_state.add(sort_state((c,d,a_prime,b_prime)))
        
        # if current_node.outcome == False:
        #     assert len(children_state) == 0
        
        for child_state in children_state:
            child_node = state_to_node.get(child_state, None)
            if child_node is not None:
                # state is already explored keep going
                pass
                # TODO: check outcome of that node
                # current_node.children.append(child_node)
                # child_node.parents.append(current_node)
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
        
        print(explored)
        
        # if the state is changing back prop it up
        prop_outcome_up(current_node)
    
    assert state_to_node[(1,0,3,2)].outcome == Outcome.LOSS
    assert state_to_node[(3,2,1,0)].outcome == Outcome.WIN

    print(f"Number of states explored: {explored}")
    # print("Best game possible")
    # print_best_game(state_to_node[starting_hand])

    play_against_perfect(start_state=starting_hand, machine_plays_first=False)

if __name__ == "__main__":
    main()
