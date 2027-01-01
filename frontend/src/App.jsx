import { useState, useEffect, useRef } from "react";
import axios from "axios";
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  NavLink,
  useNavigate,
  useLocation,
} from "react-router";
import {
  ShoppingBasket,
  LayoutDashboard,
  Boxes,
  Package,
  ReceiptText,
  ScanBarcode,
  LogOut,
  Plus,
  Minus,
  Printer,
  Search,
  X,
  Eye,
  EyeOff,
  ArrowRight,
  ChevronRight,
  TriangleAlert,
  IndianRupee,
  Trash2,
  Pencil,
  Store,
  ArrowUpRight,
  CalendarDays,
  LockKeyhole,
  UserRound,
  RefreshCw,
} from "lucide-react";
import { lazy, Suspense } from "react";
const SalesChart = lazy(() => import("./SalesChart"));
import "./App.css";

const api = axios.create({ baseURL: "/api", timeout: 15000 });
const cash = (n) =>
  Number(n).toLocaleString("en-IN", { style: "currency", currency: "INR" });
const when = (s) =>
  new Date(s).toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    dateStyle: "medium",
    timeStyle: "short",
  });
const msg = (e) => {
  const d = e.response?.data?.detail;
  return Array.isArray(d)
    ? d.map((x) => x.loc.slice(1).join(" ") + " " + x.msg).join(", ")
    : d || "Could not reach the store server. Try again.";
};
const pages = [
  ["dashboard", "Dashboard", LayoutDashboard],
  ["products", "Products", Package],
  ["inventory", "Inventory", Boxes],
  ["pos", "POS billing", ScanBarcode],
  ["sales", "Sales history", ReceiptText],
];
const pendingKey = "market-lane:pending";
function useData(path, version = 0) {
  const [res, set] = useState({});
  useEffect(() => {
    let live = true;
    if (path)
      api
        .get(path)
        .then((r) => {
          if (live) set({ path, version, data: r.data });
        })
        .catch((e) => {
          if (live) set({ path, version, error: msg(e) });
        });
    return () => {
      live = false;
    };
  }, [path, version]);
  return res.path === path && res.version === version ? res : {};
}
function Brand() {
  return (
    <div className="brand">
      <b>
        <ShoppingBasket size={24} />
      </b>
      Market Lane
    </div>
  );
}
function Login({ enter, message }) {
  const [show, toggle] = useState(false),
    [error, fail] = useState(message),
    [busy, wait] = useState(false);
  async function submit(e) {
    e.preventDefault();
    wait(true);
    fail("");
    try {
      const { data } = await api.post(
        "/auth/login",
        Object.fromEntries(new FormData(e.currentTarget)),
      );
      api.defaults.headers.common.Authorization = "Bearer " + data.access_token;
      enter((await api.get("/auth/me")).data);
    } catch (err) {
      delete api.defaults.headers.common.Authorization;
      fail(msg(err));
    } finally {
      wait(false);
    }
  }
  return (
    <main className="login">
      <div className="scene">
        <Brand />
        <div className="slogan">
          <small>STORE MANAGEMENT</small>
          <h1>
            From shelf
            <br />
            to checkout.
          </h1>
        </div>
        <img alt="" src="/market.svg" />
      </div>
      <div className="panel">
        <form onSubmit={submit}>
          <div className="badgeicon">
            <Store />
          </div>
          <h1>Welcome back</h1>
          <p>Sign in to your store account.</p>
          <label>
            Username
            <div className="field">
              <UserRound />
              <input
                name="username"
                autoComplete="username"
                placeholder="Enter username"
                required
              />
            </div>
          </label>
          <label>
            Password
            <div className="field">
              <LockKeyhole />
              <input
                type={show ? "text" : "password"}
                name="password"
                autoComplete="current-password"
                placeholder="Enter password"
                required
              />
              <button
                aria-label="Toggle password"
                className="icon"
                type="button"
                onClick={() => toggle(!show)}
              >
                {show ? <EyeOff /> : <Eye />}
              </button>
            </div>
          </label>
          {error && <p role="alert">{error}</p>}
          <button className="primary wide" disabled={busy}>
            {busy ? "Signing in…" : "Sign in"}
            <ArrowRight />
          </button>
        </form>
      </div>
    </main>
  );
}
function Modal({ title, close, children }) {
  const ref = useRef(null);
  useEffect(() => {
    const d = ref.current;
    d.showModal();
    return () => d.close();
  }, []);
  return (
    <dialog ref={ref} onCancel={close}>
      <header>
        <h2>{title}</h2>
        <button className="icon" aria-label="Close" onClick={close}>
          <X />
        </button>
      </header>
      {children}
    </dialog>
  );
}
function Bills({ rows, open }) {
  if (!rows.length) return <p className="empty">No sales recorded yet.</p>;
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th>Bill number</th>
            <th>Date & time</th>
            <th>Payment</th>
            <th>Total</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {rows.map((b) => (
            <tr key={b.id}>
              <td>
                <button className="link" onClick={() => open(b.id)}>
                  {b.bill_no}
                </button>
              </td>
              <td>{when(b.created_at)}</td>
              <td>
                <span className="pill">{b.payment_method}</span>
              </td>
              <td>
                <strong>{cash(b.total)}</strong>
              </td>
              <td>
                <button
                  aria-label="View receipt"
                  className="icon"
                  onClick={() => open(b.id)}
                >
                  <ChevronRight />
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Receipt({ id, close }) {
  const { data: b, error } = useData("/sales/" + id);
  return (
    <Modal title="Receipt" close={close}>
      {b ? (
        <>
          <article className="paper">
            <h2>{b.store_name}</h2>
            <p>{b.address}</p>
            <hr />
            <strong>{b.bill_no}</strong>
            <p>
              {when(b.created_at)} · {b.payment_method}
            </p>
            <hr />
            {b.items.map((i) => (
              <div className="row" key={i.product_id}>
                <div>
                  {i.name}
                  <p>
                    {i.qty} × {cash(i.unit_price)}
                  </p>
                </div>
                <b>{cash(i.line_total)}</b>
              </div>
            ))}
            <hr />
            <div className="row">
              <strong>Total paid</strong>
              <strong>{cash(b.total)}</strong>
            </div>
            <p>Thank you for shopping with us!</p>
          </article>
          <button className="primary wide" onClick={() => window.print()}>
            <Printer />
            Print receipt
          </button>
        </>
      ) : (
        <p>{error || "Loading…"}</p>
      )}
    </Modal>
  );
}
function Dashboard({ open, overview }) {
  const { data: d, error } = overview,
    nav = useNavigate();
  if (!d) return <p>{error || "Loading dashboard…"}</p>;
  const today = d.days.at(-1);
  const week = d.days.map((v) => ({
    ...v,
    total: Number(v.total),
    day: new Date(v.day + "T12:00:00").toLocaleDateString("en-IN", {
      weekday: "short",
    }),
  }));
  return (
    <>
      <div className="metrics">
        {[
          [IndianRupee, "Today’s sales", cash(today.total), "sales"],
          [ReceiptText, "Bills today", today.bills, "sales"],
          [Package, "Active products", d.products, "products"],
          [TriangleAlert, "Low stock", d.low, "inventory?low=1"],
        ].map(([Icon, t, v, to]) => (
          <button className="card metric" key={t} onClick={() => nav("/" + to)}>
            <span>
              <Icon />
              {t}
            </span>
            <strong>{v}</strong>
          </button>
        ))}
      </div>
      <div className="charts">
        <section className="card">
          <header>
            <h2>Sales overview</h2>
            <span className="muted">Last 7 days</span>
          </header>
          <div className="graph">
            <Suspense fallback={<p>Loading chart…</p>}>
              <SalesChart week={week} cash={cash} />
            </Suspense>
          </div>
        </section>
        <section className="card shortcuts">
          <h2>Quick actions</h2>
          {[
            [ScanBarcode, "Start billing", "pos"],
            [Plus, "Add product", "products?add=1"],
            [Boxes, "Receive stock", "inventory"],
          ].map(([Icon, label, to]) => (
            <button key={to} onClick={() => nav("/" + to)}>
              <Icon />
              {label}
              <ArrowUpRight />
            </button>
          ))}
        </section>
      </div>
      <section className="card">
        <header>
          <h2>Recent sales</h2>
          <button className="link" onClick={() => nav("/sales")}>
            View all <ArrowRight />
          </button>
        </header>
        <Bills rows={d.recent} open={open} />
      </section>
    </>
  );
}
function History({ open, version }) {
  const [day, set] = useState(""),
    [page, go] = useState(1);
  const { data, error } = useData(
    "/sales?limit=20&page=" + page + (day ? "&date=" + day : ""),
    version,
  );
  return (
    <section className="card">
      <header>
        <h2>{data ? data.count + " bills · " + cash(data.total) : "Sales"}</h2>
        <input
          type="date"
          aria-label="Sale date"
          value={day}
          onChange={(e) => {
            set(e.target.value);
            go(1);
          }}
        />
      </header>
      {data ? (
        <>
          <Bills rows={data.items} open={open} />
          <Pager page={page} go={go} more={page * 20 < data.count} />
        </>
      ) : (
        <p>{error || "Loading…"}</p>
      )}
    </section>
  );
}
function Pager({ page, go, more }) {
  return (
    (page > 1 || more) && (
      <div className="pager">
        <button disabled={page === 1} onClick={() => go(page - 1)}>
          Previous
        </button>
        Page {page}
        <button disabled={!more} onClick={() => go(page + 1)}>
          Next
        </button>
      </div>
    )
  );
}
function ProductForm({ item, categories, close, done, stock }) {
  const [error, fail] = useState(""),
    [busy, wait] = useState(false);
  async function save(e) {
    e.preventDefault();
    wait(true);
    const fields = Object.fromEntries(new FormData(e.currentTarget));
    try {
      if (stock)
        await api.post("/products/" + item.id + "/stock", {
          quantity: Number(fields.quantity),
        });
      else {
        const data = {
          ...fields,
          category_id: Number(fields.category_id),
          min_stock: Number(fields.min_stock),
        };
        if (item.id)
          await api.patch("/products/" + item.id, {
            ...data,
            active: fields.active === "true",
          });
        else await api.post("/products", data);
      }
      done(
        stock
          ? "Stock received"
          : item.id
            ? "Product updated"
            : "Product added",
      );
    } catch (err) {
      fail(msg(err));
    } finally {
      wait(false);
    }
  }
  return (
    <Modal
      title={stock ? "Receive stock" : item.id ? "Edit product" : "Add product"}
      close={close}
    >
      <form onSubmit={save}>
        {stock ? (
          <>
            <h3>{item.name}</h3>
            <p>Available now: {item.stock} units</p>
            <label>
              Quantity to add
              <input type="number" min="1" name="quantity" required />
            </label>
          </>
        ) : (
          <>
            <label>
              Product name
              <input
                required
                name="name"
                maxLength={150}
                defaultValue={item.name}
              />
            </label>
            <label>
              Barcode
              <input
                name="barcode"
                required
                maxLength={50}
                defaultValue={item.barcode}
              />
            </label>
            <label>
              Category
              <select
                required
                name="category_id"
                defaultValue={item.category_id || ""}
              >
                <option value="">Choose category</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </label>
            <div className="pair">
              <label>
                Price (₹)
                <input
                  name="price"
                  type="number"
                  step=".01"
                  min=".01"
                  required
                  defaultValue={item.price}
                />
              </label>
              <label>
                Low stock at
                <input
                  name="min_stock"
                  type="number"
                  min="0"
                  required
                  defaultValue={item.min_stock ?? 5}
                />
              </label>
            </div>
            {item.id && (
              <label>
                Status
                <select name="active" defaultValue={String(item.active)}>
                  <option value="true">Active</option>
                  <option value="false">Inactive</option>
                </select>
              </label>
            )}
          </>
        )}
        {error && <p role="alert">{error}</p>}
        <button disabled={busy} className="primary wide">
          {busy
            ? "Saving…"
            : stock
              ? "Confirm stock"
              : item.id
                ? "Save changes"
                : "Create product"}
        </button>
      </form>
    </Modal>
  );
}

function Cart({ cart, change, finish, pending, setPending }) {
  const [pay, payment] = useState("CASH"),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  const locked = busy || !!pending;
  async function send() {
    if (busy) return;
    wait(true);
    fail("");
    const data = pending || {
      request_key: crypto.randomUUID(),
      payment_method: pay,
      items: cart.map((p) => ({
        product_id: p.id,
        qty: p.qty,
        unit_price: p.price,
      })),
    };
    try {
      sessionStorage.setItem(pendingKey, JSON.stringify(data));
      setPending(data);
      const res = await api.post("/sales", data);
      sessionStorage.removeItem(pendingKey);
      setPending(null);
      finish(res.data.id);
    } catch (err) {
      if ([409, 422].includes(err.response?.status)) {
        sessionStorage.removeItem(pendingKey);
        setPending(null);
        fail(msg(err));
      } else
        fail(
          "Sale not confirmed. Retry this checkout before starting another.",
        );
    } finally {
      wait(false);
    }
  }
  const lines = pending
    ? pending.items.map((p) => ({
        id: p.product_id,
        name:
          cart.find((i) => i.id === p.product_id)?.name ||
          "Item #" + p.product_id,
        price: p.unit_price,
        qty: p.qty,
      }))
    : cart;
  const total =
    lines.reduce((v, p) => v + Math.round(Number(p.price) * 100) * p.qty, 0) /
    100;
  return (
    <section className="card cart">
      <header>
        <h2>Current bill</h2>
        <button
          className="link"
          disabled={locked || !lines.length}
          onClick={() => change(null)}
        >
          Clear
        </button>
      </header>
      {!lines.length && (
        <div className="empty">
          <ShoppingBasket size={38} />
          <p>Select products to start a bill</p>
        </div>
      )}
      {lines.map((p) => (
        <div key={p.id} className="cartline">
          <div className="row">
            <strong>{p.name}</strong>
            <button
              className="icon"
              disabled={locked}
              aria-label={"Remove " + p.name}
              onClick={() => change(p, -p.qty)}
            >
              <Trash2 />
            </button>
          </div>
          <div className="row">
            <div className="stepper">
              <button
                aria-label="Decrease"
                disabled={locked}
                onClick={() => change(p, -1)}
              >
                <Minus />
              </button>
              {p.qty}
              <button
                aria-label="Increase"
                disabled={locked || p.qty >= p.stock}
                onClick={() => change(p, 1)}
              >
                <Plus />
              </button>
            </div>
            <b>{cash(Number(p.price) * p.qty)}</b>
          </div>
        </div>
      ))}
      <div className="row total">
        Total <strong>{cash(total)}</strong>
      </div>
      <div className="pair">
        {["CASH", "UPI"].map((t) => (
          <button
            disabled={locked}
            className={(pending?.payment_method || pay) === t ? "picked" : ""}
            key={t}
            onClick={() => payment(t)}
          >
            {t}
          </button>
        ))}
      </div>
      <p className="muted">Confirm payment separately before billing.</p>
      {error && <p role="alert">{error}</p>}
      <button
        disabled={!lines.length || busy}
        className="primary wide"
        onClick={send}
      >
        {busy ? "Saving…" : pending ? "Retry same checkout" : "Complete sale"}
        <ArrowRight />
      </button>
    </section>
  );
}
function Catalogue({
  mode,
  version,
  refresh,
  cart,
  update,
  open,
  pending,
  setPending,
}) {
  const inventory = mode === "inventory",
    pos = mode === "pos";
  const query = useLocation().search;
  const [filter, setFilter] = useState(
    query.includes("low=1") ? "low" : "active",
  );
  const [q, search] = useState(""),
    [cat, select] = useState(""),
    [page, go] = useState(1);
  const [item, edit] = useState(query.includes("add=1") ? {} : null);
  const [notice, notify] = useState("");
  const categories = useData("/categories", version);
  const low = filter === "low";
  const { data, error } = useData(
    low
      ? "/inventory/low-stock"
      : "/products?" +
          new URLSearchParams({
            q,
            active: filter === "active",
            limit: 24,
            page,
            ...(cat ? { category_id: cat } : {}),
          }),
    version,
  );
  const list = low
    ? data?.filter(
        (p) =>
          (!cat || p.category_id === +cat) &&
          (p.name.toLowerCase().includes(q.toLowerCase()) ||
            p.barcode.includes(q)),
      )
    : data;
  function change(p, delta) {
    if (!p) {
      update([]);
      return;
    }
    update((old) => {
      const found = old.find((t) => t.id === p.id);
      const qty = (found?.qty || 0) + delta;
      if (qty <= 0) return old.filter((t) => t.id !== p.id);
      if (qty > p.stock) return old;
      return found
        ? old.map((t) => (t.id === p.id ? { ...p, qty } : t))
        : [...old, { ...p, qty }];
    });
  }
  function done(message) {
    edit(null);
    notify(message);
    refresh();
    go(1);
  }
  const cats = categories.data || [];
  return (
    <div className={pos ? "pos" : ""}>
      <section className="card listing">
        <header className="filters">
          <div className="field">
            <Search />
            <input
              aria-label="Search products"
              value={q}
              placeholder="Product name or barcode"
              onChange={(e) => {
                search(e.target.value);
                go(1);
              }}
              onKeyDown={(e) => {
                if (
                  pos &&
                  !pending &&
                  e.key === "Enter" &&
                  list?.length === 1
                ) {
                  change(list[0], 1);
                  search("");
                }
              }}
            />
          </div>
          <select
            aria-label="Category filter"
            value={cat}
            onChange={(e) => {
              select(e.target.value);
              go(1);
            }}
          >
            <option value="">All categories</option>
            {cats.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
          {!pos && (
            <select
              aria-label="Stock filter"
              value={filter}
              onChange={(e) => {
                setFilter(e.target.value);
                go(1);
              }}
            >
              <option value="active">Active</option>
              <option value="low">Low stock</option>
              {!inventory && <option value="inactive">Inactive</option>}
            </select>
          )}
          {!pos && !inventory && (
            <button className="primary" onClick={() => edit({})}>
              <Plus />
              Add product
            </button>
          )}
        </header>
        {notice && (
          <p className="success" role="status">
            {notice}
          </p>
        )}
        {(error || categories.error) && (
          <p role="alert">{error || categories.error}</p>
        )}
        {!data && !error ? (
          <p>Loading products…</p>
        ) : list?.length === 0 ? (
          <div className="empty">
            <Package />
            <p>{low ? "No matching low stock items" : "No products found"}</p>
          </div>
        ) : pos ? (
          <div className="tiles">
            {list?.map((p) => (
              <button
                key={p.id}
                disabled={
                  !!pending ||
                  !p.stock ||
                  cart.some((t) => t.id === p.id && t.qty >= p.stock)
                }
                onClick={() => change(p, 1)}
              >
                <small>{cats.find((c) => c.id === p.category_id)?.name}</small>
                <strong>{p.name}</strong>
                <p>{p.stock} in stock</p>
                <div className="row">
                  {cash(p.price)}
                  <Plus />
                </div>
              </button>
            ))}
          </div>
        ) : (
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Product / barcode</th>
                  <th>Category</th>
                  <th>Price</th>
                  <th>Stock</th>
                  <th>Minimum</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {list?.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <strong>{p.name}</strong>
                      <p>{p.barcode}</p>
                    </td>
                    <td>{cats.find((c) => c.id === p.category_id)?.name}</td>
                    <td>{cash(p.price)}</td>
                    <td>{p.stock}</td>
                    <td>{p.min_stock}</td>
                    <td>
                      <span
                        className={
                          "pill " +
                          (!p.active || !p.stock
                            ? "red"
                            : p.stock <= p.min_stock
                              ? "amber"
                              : "")
                        }
                      >
                        {!p.active
                          ? "Inactive"
                          : !p.stock
                            ? "Out of stock"
                            : p.stock <= p.min_stock
                              ? "Low stock"
                              : "In stock"}
                      </span>
                    </td>
                    <td>
                      <button className="link" onClick={() => edit(p)}>
                        {inventory ? (
                          <>
                            <Plus />
                            Add stock
                          </>
                        ) : (
                          <>
                            <Pencil />
                            Edit
                          </>
                        )}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {!low && <Pager page={page} go={go} more={list?.length === 24} />}
      </section>
      {item && (
        <ProductForm
          item={item}
          categories={cats}
          stock={inventory}
          close={() => edit(null)}
          done={done}
        />
      )}
      {pos && (
        <Cart
          {...{ cart, change, pending, setPending }}
          finish={(id) => {
            update([]);
            open(id);
            refresh();
          }}
        />
      )}
    </div>
  );
}
function Workspace({ user, logout }) {
  const nav = useNavigate(),
    loc = useLocation();
  const [version, bump] = useState(0),
    [bill, open] = useState(null),
    [cart, update] = useState([]);
  const [pending, setPending] = useState(() =>
    JSON.parse(sessionStorage.getItem(pendingKey) || "null"),
  );
  const refresh = () => bump((v) => v + 1);
  const overview = useData("/dashboard", version);
  const { data } = overview;
  const current = pages.find(([path]) => loc.pathname === "/" + path);
  return (
    <div className="shell">
      <aside>
        <Brand />
        <nav>
          {pages.map(([path, label, Icon]) => (
            <NavLink key={path} to={"/" + path}>
              <Icon />
              {label}
              {path === "pos" && !!cart.length && <b>{cart.length}</b>}
            </NavLink>
          ))}
        </nav>
        <div className="account">
          <div className="avatar">{user.username[0].toUpperCase()}</div>
          <div>
            <strong>{user.username}</strong>
            <p>Administrator</p>
          </div>
          <button aria-label="Sign out" className="icon" onClick={logout}>
            <LogOut />
          </button>
        </div>
      </aside>
      <main className="workspace">
        <header className="top">
          <span>
            <Store />
            {data?.store_name || "Store counter"}
          </span>
          <span>
            <CalendarDays />
            {new Date().toLocaleDateString("en-IN", {
              dateStyle: "medium",
              timeZone: "Asia/Kolkata",
            })}
            <button
              className="icon"
              aria-label="Refresh data"
              onClick={refresh}
            >
              <RefreshCw />
            </button>
          </span>
        </header>
        <div className="content">
          <header className="title">
            <h1>{current?.[1]}</h1>
            {current?.[0] !== "pos" && (
              <button className="primary" onClick={() => nav("/pos")}>
                <ScanBarcode />
                {pending ? "Recover bill" : "New sale"}
              </button>
            )}
          </header>
          <Routes>
            <Route
              path="/dashboard"
              element={<Dashboard open={open} overview={overview} />}
            />
            <Route
              path="/sales"
              element={<History open={open} version={version} />}
            />
            {["inventory", "products", "pos"].map((mode) => (
              <Route
                key={mode}
                path={"/" + mode}
                element={
                  <Catalogue
                    key={loc.pathname + loc.search}
                    {...{
                      mode,
                      version,
                      refresh,
                      cart,
                      update,
                      open,
                      pending,
                      setPending,
                    }}
                  />
                }
              />
            ))}
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </div>
      </main>
      {bill && <Receipt id={bill} close={() => open(null)} />}
    </div>
  );
}
export default function App() {
  const [user, enter] = useState(null),
    [message, setMessage] = useState("");
  useEffect(() => {
    const id = api.interceptors.response.use(
      (r) => r,
      (e) => {
        if (e.response?.status === 401 && e.config.url !== "/auth/login") {
          delete api.defaults.headers.common.Authorization;
          setMessage("Session expired. Sign in again.");
          enter(null);
        }
        return Promise.reject(e);
      },
    );
    return () => api.interceptors.response.eject(id);
  }, []);
  async function logout() {
    try {
      await api.post("/auth/logout");
      setMessage("");
    } catch {
      setMessage("Signed out locally. Server logout could not be confirmed.");
    } finally {
      delete api.defaults.headers.common.Authorization;
      enter(null);
    }
  }
  return user ? (
    <BrowserRouter>
      <Workspace user={user} logout={logout} />
    </BrowserRouter>
  ) : (
    <Login enter={enter} message={message} />
  );
}
