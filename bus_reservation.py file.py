"""
SwiftTravel - Bus Reservation System
Console-based Python application.

Features: view buses, view seats, book ticket (with unique booking ID and fare
rules), cancel ticket (seat is released), view booking, search by name/ID,
waiting list (auto-promotion on cancellation), and save/load using a JSON file.
"""

import json
import os

DATA_FILE = "bookings.json"
BOOKING_PREFIX = "ST"
FIRST_BOOKING_NUMBER = 1001
LINE = "=" * 40


# ----------------------------------------------------------------------
# CLASSES
# ----------------------------------------------------------------------
class Passenger:
    def __init__(self, name, age):
        self.name = name
        self.age = age

    def to_dict(self):
        return {"name": self.name, "age": self.age}

    @staticmethod
    def from_dict(data):
        return Passenger(data["name"], data["age"])


class Bus:
    def __init__(self, bus_id, source, destination, departure, arrival,
                 total_seats, base_fare):
        self.bus_id = bus_id
        self.route = (source, destination)  # tuple: fixed information
        self.departure = departure
        self.arrival = arrival
        self.total_seats = total_seats
        self.base_fare = base_fare

    @property
    def route_text(self):
        return f"{self.route[0]} → {self.route[1]}"

    @property
    def short_route(self):
        return f"{self.route[0]}-{self.route[1]}"


class Booking:
    def __init__(self, booking_id, passenger, journey_id, seat, fare,
                 status="CONFIRMED"):
        self.booking_id = booking_id
        self.passenger = passenger
        self.journey_id = journey_id
        self.seat = seat
        self.fare = fare
        self.status = status

    def to_dict(self):
        return {
            "booking_id": self.booking_id,
            "passenger": self.passenger.to_dict(),
            "journey_id": self.journey_id,
            "seat": self.seat,
            "fare": self.fare,
            "status": self.status,
        }

    @staticmethod
    def from_dict(data):
        return Booking(
            data["booking_id"],
            Passenger.from_dict(data["passenger"]),
            data["journey_id"],
            data["seat"],
            data["fare"],
            data["status"],
        )


class ReservationSystem:
    def __init__(self):
        self.buses = {
            "B101": Bus("B101", "Pune", "Mumbai", "08:00 AM", "12:00 PM", 10, 450),
            "B102": Bus("B102", "Pune", "Nashik", "09:30 AM", "01:00 PM", 12, 350),
        }
        self.bookings = []       # list of Booking objects
        self.waiting_list = []   # list of dicts: name, age, journey_id
        self.next_number = FIRST_BOOKING_NUMBER

    # ---------------- seats ----------------
    def booked_seats(self, bus_id):
        """Set of seat numbers currently held by CONFIRMED bookings."""
        return {b.seat for b in self.bookings
                if b.journey_id == bus_id and b.status == "CONFIRMED"}

    def available_seats(self, bus_id):
        bus = self.buses[bus_id]
        taken = self.booked_seats(bus_id)
        return [s for s in range(1, bus.total_seats + 1) if s not in taken]

    # ---------------- bookings ----------------
    def generate_booking_id(self):
        booking_id = f"{BOOKING_PREFIX}{self.next_number}"
        self.next_number += 1
        return booking_id

    def find_booking(self, booking_id):
        for b in self.bookings:
            if b.booking_id == booking_id:
                return b
        return None

    def create_booking(self, passenger, bus_id, seat):
        fare = calculate_fare(self.buses[bus_id].base_fare, passenger.age)
        booking = Booking(self.generate_booking_id(), passenger, bus_id, seat, fare)
        self.bookings.append(booking)
        return booking

    def cancel_booking(self, booking):
        booking.status = "CANCELLED"   # seat is released automatically
        return self.promote_waiting_list(booking.journey_id)

    def promote_waiting_list(self, bus_id):
        """Fill free seats from the waiting list, keeping original order."""
        promoted = []
        free = self.available_seats(bus_id)
        waiting_for_bus = [w for w in self.waiting_list if w["journey_id"] == bus_id]
        for seat, person in zip(free, waiting_for_bus):
            passenger = Passenger(person["name"], person["age"])
            promoted.append(self.create_booking(passenger, bus_id, seat))
            self.waiting_list.remove(person)  # others keep their order
        return promoted

    def search(self, text):
        text = text.strip().lower()
        return [b for b in self.bookings
                if text == b.booking_id.lower() or text in b.passenger.name.lower()]


# ----------------------------------------------------------------------
# HELPER FUNCTIONS
# ----------------------------------------------------------------------
def calculate_fare(base_fare, age):
    if age < 12:
        return base_fare * 0.5
    elif age < 60:
        return base_fare
    else:
        return base_fare * 0.7


def money(amount):
    return f"₹{amount:g}"


def get_int(prompt, minimum, maximum, field="Value"):
    """Keep asking until the user types a valid whole number in range."""
    while True:
        try:
            value = int(input(prompt).strip())
        except ValueError:
            print(f"Invalid input.\n{field} must be a number.\nPlease try again.\n")
            continue
        if minimum <= value <= maximum:
            return value
        print(f"{field} must be between {minimum} and {maximum}.\nPlease try again.\n")


def get_name(prompt):
    while True:
        name = input(prompt).strip()
        if name and name.replace(" ", "").isalpha():
            return name.title()
        print("Invalid input.\nName must contain only letters and spaces.\n"
              "Please try again.\n")


def get_bus_id(system, prompt="Enter journey ID: "):
    while True:
        bus_id = input(prompt).strip().upper()
        if bus_id in system.buses:
            return bus_id
        print(f"Journey '{bus_id}' not found. Valid IDs: "
              f"{', '.join(sorted(system.buses))}\n")


def show_booking(system, booking, title="BOOKING DETAILS"):
    bus = system.buses[booking.journey_id]
    print(f"\n{LINE}\n {title}\n{LINE}")
    print(f"Booking ID : {booking.booking_id}")
    print(f"Passenger  : {booking.passenger.name}")
    print(f"Journey    : {booking.journey_id}")
    print(f"Route      : {bus.route_text}")
    print(f"Seat       : {booking.seat:02d}")
    print(f"Fare       : {money(booking.fare)}")
    print(f"Status     : {booking.status}")
    print(LINE)


# ----------------------------------------------------------------------
# FILE HANDLING
# ----------------------------------------------------------------------
def save_data(system):
    data = {
        "next_number": system.next_number,
        "bookings": [b.to_dict() for b in system.bookings],
        "waiting_list": system.waiting_list,
    }
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError as err:
        print(f"Could not save data: {err}")


def load_data(system):
    if not os.path.exists(DATA_FILE):
        return
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        system.bookings = [Booking.from_dict(d) for d in data["bookings"]]
        system.waiting_list = data.get("waiting_list", [])
        system.next_number = data["next_number"]
        print(f"Loaded {len(system.bookings)} booking(s) from {DATA_FILE}.")
    except (OSError, json.JSONDecodeError, KeyError) as err:
        print(f"Could not read saved data ({err}). Starting fresh.")
    finally:
        pass


# ----------------------------------------------------------------------
# MENU FEATURES
# ----------------------------------------------------------------------
def display_menu():
    print(f"\n{'=' * 37}\n BUS RESERVATION SYSTEM\n{'=' * 37}")
    print("1. View Buses")
    print("2. View Available Seats")
    print("3. Book Ticket")
    print("4. Cancel Ticket")
    print("5. View Booking")
    print("6. Search Passenger / Booking")
    print("7. View Waiting List")
    print("8. Exit")


def view_buses(system):
    print("\n" + "-" * 57)
    print(f"{'ID':<6}{'ROUTE':<16}{'TIME':<11}{'FARE':<8}SEATS")
    print("-" * 57)
    for bus_id, bus in sorted(system.buses.items()):
        print(f"{bus_id:<6}{bus.short_route:<16}{bus.departure:<11}"
              f"{money(bus.base_fare):<8}{len(system.available_seats(bus_id))}")
    print("-" * 57)


def view_seats(system):
    bus_id = get_bus_id(system)
    bus = system.buses[bus_id]
    taken = system.booked_seats(bus_id)
    available = system.available_seats(bus_id)

    print(f"\n BUS {bus_id}  ({bus.route_text})")
    for seat in range(1, bus.total_seats + 1):
        label = "[XX]" if seat in taken else f"[{seat:02d}]"
        print(f" {label}", end="  " if seat % 2 else "\n")
    if bus.total_seats % 2:
        print()
    print(f"\nAvailable: {' '.join(f'{s:02d}' for s in available) or 'None'}")
    print(f"Booked   : {' '.join(f'{s:02d}' for s in sorted(taken)) or 'None'}")


def book_ticket(system):
    name = get_name("Enter passenger name: ")
    age = get_int("Enter age: ", 1, 120, "Age")
    bus_id = get_bus_id(system)
    available = system.available_seats(bus_id)

    if not available:
        print(f"\nSorry, bus {bus_id} is full.")
        choice = input("Join the waiting list? (yes/no): ").strip().lower()
        if choice == "yes":
            system.waiting_list.append(
                {"name": name, "age": age, "journey_id": bus_id})
            position = sum(1 for w in system.waiting_list
                           if w["journey_id"] == bus_id)
            print(f"Added to waiting list. Your position: {position}")
            save_data(system)
        return

    print(f"Available seats: {' '.join(f'{s:02d}' for s in available)}")
    seat = get_int("Select seat: ", 1, system.buses[bus_id].total_seats, "Seat")
    if seat not in available:
        print("Sorry, that seat is already booked.")
        return

    print("Processing booking...")
    booking = system.create_booking(Passenger(name, age), bus_id, seat)
    save_data(system)
    print("Booking successful!")
    show_booking(system, booking, "BOOKING CONFIRMED")


def cancel_ticket(system):
    booking_id = input("Enter Booking ID: ").strip().upper()
    booking = system.find_booking(booking_id)
    if booking is None:
        print("Booking not found.")
        return
    if booking.status == "CANCELLED":
        print("This booking is already cancelled.")
        return

    print("Booking found.")
    print(f"Passenger: {booking.passenger.name}")
    print(f"Seat: {booking.seat:02d}")
    if input("Cancel booking? (yes/no): ").strip().lower() != "yes":
        print("Cancellation aborted.")
        return

    promoted = system.cancel_booking(booking)
    save_data(system)
    print("Booking cancelled successfully.")
    print(f"Seat {booking.seat:02d} is now available.")
    for new in promoted:
        print(f"\nWaiting list: {new.passenger.name} confirmed on seat "
              f"{new.seat:02d} (Booking ID {new.booking_id}).")


def view_booking(system):
    booking_id = input("Enter Booking ID: ").strip().upper()
    booking = system.find_booking(booking_id)
    if booking:
        show_booking(system, booking)
    else:
        print("Booking not found.")


def search_booking(system):
    text = input("Enter passenger name or booking ID: ").strip()
    if not text:
        print("Please type something to search.")
        return
    results = system.search(text)
    if not results:
        print("No matching bookings found.")
        return
    print("\nSearch Results")
    print("-" * 39)
    for b in results:
        print(f"Booking ID : {b.booking_id}")
        print(f"Passenger  : {b.passenger.name}")
        print(f"Journey    : {b.journey_id}")
        print(f"Seat       : {b.seat:02d}")
        print(f"Status     : {b.status}")
        print("-" * 39)


def view_waiting_list(system):
    if not system.waiting_list:
        print("Waiting list is empty.")
        return
    print("\nWAITING LIST")
    for i, w in enumerate(system.waiting_list, start=1):
        print(f"{i}. {w['name']} (age {w['age']}) - bus {w['journey_id']}")


# ----------------------------------------------------------------------
# MAIN LOOP
# ----------------------------------------------------------------------
def main():
    system = ReservationSystem()
    load_data(system)

    actions = {
        "1": view_buses,
        "2": view_seats,
        "3": book_ticket,
        "4": cancel_ticket,
        "5": view_booking,
        "6": search_booking,
        "7": view_waiting_list,
    }

    while True:
        display_menu()
        try:
            choice = input("Enter your choice: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting...")
            break
        if choice == "8":
            save_data(system)
            print("Data saved. Thank you for using SwiftTravel!")
            break
        action = actions.get(choice)
        if action:
            try:
                action(system)
            except (EOFError, KeyboardInterrupt):
                print("\nCancelled.")
                break
        else:
            print("Invalid choice. Please enter a number from 1 to 8.")


if __name__ == "__main__":
    main()
