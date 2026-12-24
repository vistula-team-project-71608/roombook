const OPENING_HOUR = 8;
const CLOSING_HOUR = 20;
const DAY_MINUTES = (CLOSING_HOUR - OPENING_HOUR) * 60;

const state = { rooms: [], reservations: [], day: toIsoDate(new Date()) };
const $ = (selector, parent = document) => parent.querySelector(selector);

const reservationForm = $("#reservation-form");
const roomForm = $("#room-form");
const searchForm = $("#search-form");
const buildingFilter = $("#building-filter");
const organizerFilter = $("#organizer-filter");

function toIsoDate(date) {
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

function toMinutes(time) {
  const [hours, minutes] = time.split(":").map(Number);
  return (hours - OPENING_HOUR) * 60 + minutes;
}

function toTime(minutes) {
  const hours = String(OPENING_HOUR + Math.floor(minutes / 60)).padStart(2, "0");
  return `${hours}:${String(minutes % 60).padStart(2, "0")}`;
}

function element(tag, text = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

function button(text, onClick, className = "") {
  const node = element("button", text, className);
  node.type = "button";
  node.addEventListener("click", onClick);
  return node;
}

function equipment(room) {
  const items = [];
  if (room.has_projector) items.push("Projector");
  if (room.has_computers) items.push("Computers");
  return items.join(", ") || "None";
}

async function api(path, method = "GET", body) {
  let response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: { "Content-Type": "application/json" },
      body: body && JSON.stringify(body),
    });
  } catch {
    throw new Error("The server is not responding. Check that it is running.");
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "The request failed. Try again.");
  return data;
}

let messageTimer;

function showMessage(text) {
  clearTimeout(messageTimer);
  $("#message").textContent = text;
  messageTimer = setTimeout(() => ($("#message").textContent = ""), 3500);
}

async function loadSchedule() {
  const day = state.day;
  try {
    const [rooms, reservations] = await Promise.all([
      api("/rooms"),
      api(`/reservations?date=${day}`),
    ]);
    if (day !== state.day) return;
    state.rooms = rooms;
    state.reservations = reservations;
    updateBuildings();
    renderSchedule();
    renderRooms();
  } catch (error) {
    showMessage(error.message);
  }
}

function updateBuildings() {
  const selected = buildingFilter.value;
  const buildings = [...new Set(state.rooms.map((room) => room.building))].sort();
  buildingFilter.replaceChildren(new Option("All buildings", ""));
  for (const building of buildings) buildingFilter.add(new Option(building));
  if (buildings.includes(selected)) buildingFilter.value = selected;
}

function renderSchedule() {
  const date = new Date(`${state.day}T00:00`);
  $("#day-title").textContent = date.toLocaleDateString("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
  $("#day").value = state.day;
  $("#new-reservation").disabled = state.rooms.length === 0;
  renderBoard();
}

function renderBoard() {
  const board = $("#board");
  const building = buildingFilter.value;
  const organizer = organizerFilter.value.trim().toLowerCase();
  const rooms = state.rooms.filter((room) => !building || room.building === building);
  const roomIds = new Set(rooms.map((room) => room.id));
  const matches = state.reservations.filter((item) =>
    roomIds.has(item.room_id) && item.organizer.toLowerCase().includes(organizer)
  );
  const matchingRooms = new Set(matches.map((item) => item.room_id));
  const matchingIds = new Set(matches.map((item) => item.id));
  const visible = rooms.filter((room) => !organizer || matchingRooms.has(room.id));
  const summary = $("#filter-summary");
  summary.textContent = "";
  if (state.rooms.length === 0) {
    board.replaceChildren(element("p", "No rooms yet. Add one in Rooms.", "empty"));
    return;
  }
  if (visible.length === 0) {
    summary.textContent = "No matching reservations. Try another name, building or date.";
  } else if (organizer || building) {
    summary.textContent = `${matches.length} reservation${matches.length === 1 ? "" : "s"}`;
  }
  board.replaceChildren(hoursRow(), ...visible.map((room) => roomRow(room, matchingIds)));
}

function hoursRow() {
  const row = element("div", "", "board-row");
  const hours = element("div", "", "hours");
  for (let hour = OPENING_HOUR; hour < CLOSING_HOUR; hour++) {
    hours.append(element("span", toTime((hour - OPENING_HOUR) * 60)));
  }
  row.append(element("div", "", "board-room"), hours);
  return row;
}

function roomRow(room, matchingIds) {
  const row = element("div", "", "board-row");
  const label = element("div", "", "board-room");
  label.append(element("strong", room.name), element("span", `${room.capacity} seats`));

  const track = element("div", "", "track");
  if (state.day < toIsoDate(new Date())) {
    track.classList.add("closed");
  } else {
    track.addEventListener("click", (event) => {
      if (event.target !== track) return;
      const position = event.offsetX / track.clientWidth;
      const start = Math.min(Math.floor(position * 24) * 30, DAY_MINUTES - 30);
      openReservation({
        room_id: room.id,
        start_time: toTime(start),
        end_time: toTime(Math.min(start + 60, DAY_MINUTES)),
      });
    });
  }

  state.reservations
    .filter((reservation) => reservation.room_id === room.id)
    .forEach((item) => track.append(bookingBlock(item, matchingIds.has(item.id))));
  row.append(label, track);
  return row;
}

function bookingBlock(reservation, matches) {
  const start = toMinutes(reservation.start_time);
  const end = toMinutes(reservation.end_time);
  const time = `${toTime(start)}–${toTime(end)}`;
  const block = button("", () => openReservation(reservation));
  block.disabled = !matches;
  block.append(element("span", matches ? reservation.title : "Busy"), element("span", time));
  block.title = matches ? `${reservation.title}, ${time}, ${reservation.organizer}` : `Busy, ${time}`;
  block.style.left = `calc(${(start / DAY_MINUTES) * 100}% + 2px)`;
  block.style.width = `calc(${((end - start) / DAY_MINUTES) * 100}% - 5px)`;
  return block;
}

function renderRooms() {
  const rows = state.rooms.map((room) => {
    const row = roomCells(room);
    const actions = element("td");
    const edit = button("Edit", () => openRoom(room));
    edit.setAttribute("aria-label", `Edit room ${room.name}`);
    actions.append(edit);
    row.append(actions);
    return row;
  });
  $("#room-rows").replaceChildren(...rows);
}

function roomCells(room) {
  const row = element("tr");
  row.append(
    element("td", room.name),
    element("td", room.building),
    element("td", String(room.capacity)),
    element("td", equipment(room)),
  );
  return row;
}

function openForm(form, values, heading) {
  form.reset();
  $(".error", form).textContent = "";
  $("h2", form).textContent = heading;
  form.dataset.id = values.id ?? "";
  $("[data-delete]", form).hidden = !values.id;
  for (const [name, value] of Object.entries(values)) {
    const field = form.elements[name];
    if (!field) continue;
    if (field.type === "checkbox") field.checked = value;
    else field.value = name.endsWith("_time") ? value.slice(0, 5) : value;
  }
  form.closest("dialog").showModal();
}

function openReservation(values = {}) {
  const options = state.rooms.map((room) => {
    const option = element("option", `${room.name} (${room.capacity} seats)`);
    option.value = room.id;
    return option;
  });
  reservationForm.elements.room_id.replaceChildren(...options);
  const today = toIsoDate(new Date());
  const defaults = {
    date: state.day < today ? today : state.day,
    start_time: "10:00",
    end_time: "11:00",
  };
  openForm(
    reservationForm,
    { ...defaults, ...values },
    values.id ? "Change reservation" : "New reservation",
  );
}

function openRoom(room = {}) {
  openForm(roomForm, room, room.id ? `Edit room ${room.name}` : "Add room");
}

function readReservation() {
  const data = Object.fromEntries(new FormData(reservationForm));
  data.room_id = Number(data.room_id);
  data.attendees = Number(data.attendees);
  return data;
}

function readRoom() {
  const fields = roomForm.elements;
  return {
    name: fields.name.value,
    building: fields.building.value,
    capacity: Number(fields.capacity.value),
    has_projector: fields.has_projector.checked,
    has_computers: fields.has_computers.checked,
  };
}

function connectForm(form, path, read, label, deletedText) {
  const dialog = form.closest("dialog");
  const run = async (action) => {
    const controls = form.querySelectorAll("button");
    controls.forEach((control) => (control.disabled = true));
    try {
      await action();
    } catch (error) {
      $(".error", form).textContent = error.message;
    } finally {
      controls.forEach((control) => (control.disabled = false));
    }
  };

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    run(async () => {
      const data = read();
      const id = form.dataset.id;
      await api(id ? `${path}/${id}` : path, id ? "PUT" : "POST", data);
      if (data.date) state.day = data.date;
      dialog.close();
      showMessage(`${label} saved`);
      await loadSchedule();
    });
  });

  $("[data-delete]", form).addEventListener("click", (event) => {
    if (!confirm(`${event.target.textContent}? This cannot be undone.`)) return;
    run(async () => {
      await api(`${path}/${form.dataset.id}`, "DELETE");
      dialog.close();
      showMessage(deletedText);
      await loadSchedule();
    });
  });

  $("[data-close]", form).addEventListener("click", () => dialog.close());
}

function showView(name) {
  for (const tab of document.querySelectorAll("nav button")) {
    const active = tab.dataset.view === name;
    $(`#view-${tab.dataset.view}`).hidden = !active;
    if (active) tab.setAttribute("aria-current", "page");
    else tab.removeAttribute("aria-current");
  }
  if (name === "search") {
    const today = toIsoDate(new Date());
    searchForm.elements.date.value = state.day < today ? today : state.day;
    $("#search-results").replaceChildren();
  }
}

async function searchRooms(event) {
  event.preventDefault();
  const search = Object.fromEntries(new FormData(searchForm));
  search.projector = searchForm.elements.projector.checked;
  search.computers = searchForm.elements.computers.checked;
  const results = $("#search-results");
  try {
    const rooms = await api(`/rooms/available?${new URLSearchParams(search)}`);
    if (rooms.length === 0) {
      const text = "No free room matches. Try another time or fewer people.";
      results.replaceChildren(element("p", text, "empty"));
      return;
    }
    const table = element("table");
    const head = table.createTHead().insertRow();
    for (const title of ["Free room", "Building", "Seats", "Equipment", ""]) {
      head.append(element("th", title));
    }
    const body = table.createTBody();
    for (const room of rooms) {
      const row = roomCells(room);
      const actions = element("td");
      const reserve = () => {
        showView("schedule");
        openReservation({
          room_id: room.id,
          date: search.date,
          start_time: search.start_time,
          end_time: search.end_time,
          attendees: search.people,
        });
      };
      actions.append(button("Reserve", reserve, "primary"));
      row.append(actions);
      body.append(row);
    }
    const wrapper = element("div", "", "table-scroll");
    wrapper.append(table);
    results.replaceChildren(wrapper);
  } catch (error) {
    results.replaceChildren(element("p", error.message, "error"));
  }
}

function changeDay(day) {
  state.day = day;
  loadSchedule();
}

function moveDay(offset) {
  const date = new Date(`${state.day}T00:00`);
  date.setDate(date.getDate() + offset);
  changeDay(toIsoDate(date));
}

for (const select of document.querySelectorAll("[data-times]")) {
  for (let minutes = 0; minutes <= DAY_MINUTES; minutes += 15) {
    select.append(new Option(toTime(minutes)));
  }
}
for (const [name, time] of [["start_time", "10:00"], ["end_time", "12:00"]]) {
  searchForm.elements[name].value = time;
}

for (const tab of document.querySelectorAll("nav button")) {
  tab.addEventListener("click", () => showView(tab.dataset.view));
}
buildingFilter.addEventListener("change", renderBoard);
organizerFilter.addEventListener("input", renderBoard);
$("#reset-filters").addEventListener("click", () => {
  buildingFilter.value = "";
  organizerFilter.value = "";
  renderBoard();
});
$("#previous-day").addEventListener("click", () => moveDay(-1));
$("#next-day").addEventListener("click", () => moveDay(1));
$("#today").addEventListener("click", () => changeDay(toIsoDate(new Date())));
$("#day").addEventListener("change", (event) => {
  if (event.target.value) changeDay(event.target.value);
});
$("#new-reservation").addEventListener("click", () => openReservation());
$("#new-room").addEventListener("click", () => openRoom());
searchForm.addEventListener("submit", searchRooms);
connectForm(reservationForm, "/reservations", readReservation, "Reservation", "Reservation cancelled");
connectForm(roomForm, "/rooms", readRoom, "Room", "Room deleted");
loadSchedule();
