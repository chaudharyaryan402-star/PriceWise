import { useState, useEffect } from "react";

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

import {
  ShoppingCart,
  TrendingUp,
  TrendingDown,
  Activity,
  RefreshCw,
} from "lucide-react";

import "./App.css";

const API = import.meta.env.DEV
  ? "http://127.0.0.1:5000"
  : "https://pricewise-intelligence.onrender.com";

function App() {
  const [product, setProduct] = useState("Samsung Galaxy S24");
  const [seller, setSeller] = useState("Amazon");
  const [currentPrice, setCurrentPrice] = useState(26000);
  const [discount, setDiscount] = useState(15);
  const [rating, setRating] = useState(4.5);

  const [iphoneModels, setIphoneModels] = useState([]);
  const [mobileModels, setMobileModels] = useState([]);

  const [comparison, setComparison] = useState(null);
  const [recommendation, setRecommendation] = useState(null);
  const [history, setHistory] = useState(null);
  const [livePrices, setLivePrices] = useState(null);

  const [liveLoading, setLiveLoading] = useState(false);
  const [liveError, setLiveError] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [amazonPrice, setAmazonPrice] = useState("");
  const [flipkartPrice, setFlipkartPrice] = useState("");

  // =====================================
  // LOAD MOBILE CATALOG
  // =====================================

  useEffect(() => {
    async function loadCatalog() {
      try {
        const response = await fetch(`${API}/api/mobiles`);

        if (!response.ok) {
          throw new Error("Mobile catalog API failed.");
        }

        const data = await response.json();

        setMobileModels(data.products || []);
      } catch (err) {
        console.error("Mobile catalog error:", err);
      }
    }

    loadCatalog();
  }, []);

  // =====================================
  // LOAD IPHONE CATALOG
  // =====================================

  useEffect(() => {
    async function loadIphones() {
      try {
        const response = await fetch(`${API}/api/iphones`);

        if (!response.ok) {
          throw new Error("iPhone catalog API failed.");
        }

        const data = await response.json();

        setIphoneModels(data.products || []);
      } catch (err) {
        console.error("iPhone catalog error:", err);
      }
    }

    loadIphones();
  }, []);

  // =====================================
  // PRICE HISTORY
  // =====================================

  const loadHistory = async () => {
    if (!product.trim()) {
      setHistory(null);
      return;
    }

    try {
      const response = await fetch(
        `${API}/api/price-history?product_name=${encodeURIComponent(product)}`,
      );

      const data = await response.json();

      if (!response.ok || data.status !== "success") {
        throw new Error(data.message || "Could not load price history.");
      }

      setHistory(data.price_history);
    } catch (err) {
      console.error("History error:", err);
      setHistory(null);
    }
  };

  useEffect(() => {
    let cancelled = false;

    const timer = setTimeout(async () => {
      if (!product.trim()) {
        setHistory(null);
        return;
      }

      try {
        const response = await fetch(
          `${API}/api/price-history?product_name=${encodeURIComponent(product)}`,
        );

        const data = await response.json();

        if (!cancelled && response.ok && data.status === "success") {
          setHistory(data.price_history);
        }
      } catch (err) {
        console.error("History error:", err);
      }
    }, 800);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [product]);

  // =====================================
  // CHANGE PRODUCT
  // =====================================

  const changeProduct = (value) => {
    setProduct(value);
    setLivePrices(null);
    setLiveError("");
    setRecommendation(null);
    setComparison(null);
    setHistory(null);
    setError("");
    setAmazonPrice("");
    setFlipkartPrice("");
  };

  // =====================================
  // RECOMMENDATION API
  // =====================================

  const getRecommendation = async () => {
  setError("");
  setRecommendation(null);

  if (!product.trim()) {
    setError("Please enter a product name.");
    return;
  }

  if (!Number.isFinite(Number(currentPrice)) ||
      Number(currentPrice) <= 0) {
    setError("Please enter a valid current price.");
    return;
  }

  setLoading(true);

  try {
    const today = new Date();

    const date = [
      today.getFullYear(),
      String(today.getMonth() + 1).padStart(2, "0"),
      String(today.getDate()).padStart(2, "0"),
    ].join("-");

    const response = await fetch(
      `${API}/api/recommendation`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          date: date,
          product_name: product.trim(),
          seller: seller,
          current_price: Number(currentPrice),
          discount: Number(discount),
          rating: Number(rating),
        }),
      }
    );

    const data = await response.json();

    if (!response.ok || data.status !== "success") {
      throw new Error(
        data.message || "Recommendation failed."
      );
    }

    setRecommendation(data);

    console.log("Recommendation:", data);

  } catch (err) {
    setError(err.message);

  } finally {
    setLoading(false);
  }
};

  // =====================================
  // LIVE PRICE SEARCH
  // =====================================

  const getLivePrices = async () => {
    setLiveLoading(true);
    setLiveError("");
    setLivePrices(null);

    try {
      const response = await fetch(`${API}/api/live-prices`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          product_name: product.trim(),
        }),
      });

      const data = await response.json();

      if (!response.ok || data.status !== "success") {
        throw new Error(data.message || "Live price search failed.");
      }

      const items = [];

      for (const entry of data.live_prices || []) {
        if (!entry || typeof entry !== "object") {
          continue;
        }

        // Handle nested API response
        if (Array.isArray(entry.results)) {
          items.push(...entry.results);
        }

        // Handle flat Apify response
        for (const platform of [
          "amazon",
          "flipkart",
          "reliance",
          "croma",
          "vijay_sales",
        ]) {
          const price = Number(entry[`${platform}_price`]);

          if (Number.isFinite(price) && price > 0) {
            items.push({
              platform,
              product_name: entry[`${platform}_product_name`] || product,
              price,
              rating: entry[`${platform}_rating`] ?? null,
              in_stock: entry[`${platform}_in_stock`] ?? null,
              url:
                entry[`${platform}_url`] ||
                entry[`${platform}_product_url`] ||
                null,
            });
          }
        }
      }

      const validItems = items.filter(
        (item) =>
          item && Number.isFinite(Number(item.price)) && Number(item.price) > 0,
      );

      if (validItems.length === 0) {
        setLiveError("No valid prices returned. Check the live API response.");
        return;
      }

      setLivePrices(validItems);

      loadHistory();
    } catch (err) {
      setLiveError(err.message);
    } finally {
      setLiveLoading(false);
    }
  };

  // =====================================
  // SELLER COMPARISON
  // =====================================

  const compareSellers = async () => {
    setError("");
    setComparison(null);

    try {
      const response = await fetch(`${API}/api/compare-sellers`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          product_name: product.trim(),
          seller_prices: {
            Amazon: Number(amazonPrice),
            Flipkart: Number(flipkartPrice),
          },
        }),
      });

      const data = await response.json();

      if (!response.ok || data.status !== "success") {
        throw new Error(data.message || "Seller comparison failed.");
      }

      setComparison(data.comparison);
    } catch (err) {
      setError(err.message);
    }
  };

  // =====================================
  // DISPLAY VALUES
  // =====================================

  const decision = recommendation?.recommendation?.decision || "NOT ANALYZED";

  const predictedPrice = recommendation?.recommendation?.predicted_price;

  const explainability = recommendation?.explainability;

  const chartData = history?.history || [];

  const formatPrice = (value) => {
    if (value == null || value === "") {
      return "—";
    }

    return `₹${Number(value).toLocaleString("en-IN")}`;
  };

  const today = new Date();

  const dateString = [
    today.getFullYear(),
    String(today.getMonth() + 1).padStart(2, "0"),
    String(today.getDate()).padStart(2, "0"),
  ].join("-");

  // =====================================
  // DASHBOARD UI
  // =====================================

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">
            <ShoppingCart size={24} />
          </div>

          <div>
            <h2>PriceWise</h2>
            <p>Explainable E-Commerce Intelligence</p>
          </div>
        </div>

        <span className="status">
          <span className="status-dot"></span>
          Dashboard
        </span>
      </header>

      <main className="container">
        <section className="welcome">
          <div>
            <p className="eyebrow">SMART SHOPPING ASSISTANT</p>

            <h1>Make smarter buying decisions.</h1>

            <p className="subtitle">
              Analyze prices, compare sellers and understand when to buy.
            </p>
          </div>
        </section>

        {error && <div className="error">{error}</div>}

        <section className="dashboard-grid">
          <div className="panel input-panel">
            <h2>Product Analysis</h2>

            <p className="panel-subtitle">Search for any mobile or product.</p>

            <label>Search Product</label>

            <input
              type="text"
              list="mobile-catalog"
              placeholder="Enter mobile or product name..."
              value={product}
              onChange={(e) => changeProduct(e.target.value)}
            />

            <datalist id="mobile-catalog">
              {mobileModels.map((mobile, index) => (
                <option key={`${mobile.name}-${index}`} value={mobile.name} />
              ))}
            </datalist>

            <label>Select iPhone Model</label>

            <select
              value=""
              onChange={(e) => {
                if (e.target.value) {
                  changeProduct(e.target.value);
                }
              }}
            >
              <option value="">Choose an iPhone</option>

              {iphoneModels.map((model, index) => {
                const name = typeof model === "string" ? model : model.name;

                return (
                  <option key={index} value={name}>
                    {name}
                  </option>
                );
              })}
            </select>

            <label>Seller</label>

            <select
              value={seller}
              onChange={(e) => {
                setSeller(e.target.value);
                setRecommendation(null);
              }}
            >
              <option value="Amazon">Amazon</option>
              <option value="Flipkart">Flipkart</option>
              <option value="Croma">Croma</option>
              <option value="Reliance Digital">Reliance Digital</option>
              <option value="Vijay Sales">Vijay Sales</option>
            </select>

            <label>Current Price (₹)</label>

            <input
              type="number"
              min="1"
              value={currentPrice}
              onChange={(e) => {
                setCurrentPrice(e.target.value);
                setRecommendation(null);
              }}
            />

            <div className="two-inputs">
              <div>
                <label>Discount (%)</label>

                <input
                  type="number"
                  min="0"
                  max="100"
                  value={discount}
                  onChange={(e) => {
                    setDiscount(e.target.value);
                    setRecommendation(null);
                  }}
                />
              </div>

              <div>
                <label>Rating</label>

                <input
                  type="number"
                  min="0"
                  max="5"
                  step="0.1"
                  value={rating}
                  onChange={(e) => {
                    setRating(e.target.value);
                    setRecommendation(null);
                  }}
                />
              </div>
            </div>

            <button
  className="primary-button"
  onClick={getRecommendation}
  disabled={
    loading ||
    !product.trim() ||
    !Number.isFinite(Number(currentPrice)) ||
    Number(currentPrice) <= 0
  }
>
  {loading ? "Analyzing..." : "Analyze Product"}

  {!loading && <TrendingUp size={18} />}
</button>
          </div>

          <div className="panel recommendation-panel">
            <div className="panel-heading">
              <div>
                <h2>Purchase Recommendation</h2>

                <p className="panel-subtitle">AI-powered price analysis</p>
              </div>

              <Activity size={24} />
            </div>

            <div
              className={`decision decision-${decision
                .toLowerCase()
                .replaceAll(" ", "-")}`}
            >
              {decision}
            </div>

            {recommendation ? (
              <>
                <div className="price-results">
                  <div>
                    <span>Current Price</span>
                    <h2>{formatPrice(currentPrice)}</h2>
                  </div>

                  <div>
                    <span>Predicted Price</span>
                    <h2>{formatPrice(predictedPrice)}</h2>
                  </div>
                </div>

                <p className="recommendation-text">
                  {recommendation.recommendation?.explanation}
                </p>

                {recommendation.warnings?.map((warning, index) => (
                  <p className="panel-subtitle" key={index}>
                    {warning}
                  </p>
                ))}
              </>
            ) : (
              <p className="empty-message">
                Analyze a product to see your buying recommendation.
              </p>
            )}
          </div>
        </section>

        {/* LIVE PRICE COMPARISON */}

        <section className="panel">
          <div className="panel-heading">
            <div>
              <h2>Live Price Comparison</h2>

              <p className="panel-subtitle">
                Search latest prices across online stores.
              </p>
            </div>

            <Activity size={24} />
          </div>

          <button
            className="primary-button"
            onClick={getLivePrices}
            disabled={liveLoading || !product.trim()}
          >
            {liveLoading ? "Fetching Live Prices..." : "Get Live Prices"}

            <RefreshCw size={18} />
          </button>

          {liveError && <div className="error">{liveError}</div>}

          {livePrices && (
            <>
              <div className="price-results">
                {livePrices.map((item, index) => (
                  <div className="stat-card" key={index}>
                    <h3>{String(item.platform || "Store").toUpperCase()}</h3>

                    <p>{item.product_name}</p>

                    <h2>{formatPrice(item.price)}</h2>

                    <p>Rating: {item.rating ?? "N/A"}</p>

                    <p>
                      {item.in_stock == null
                        ? "Stock unknown"
                        : item.in_stock
                          ? "In Stock"
                          : "Out of Stock"}
                    </p>

                    <button
                      className="secondary-button"
                      onClick={() => {
                        setCurrentPrice(Number(item.price));
                        setSeller(
                          String(item.platform).toLowerCase() === "amazon"
                            ? "Amazon"
                            : String(item.platform).toLowerCase() === "flipkart"
                              ? "Flipkart"
                              : seller,
                        );
                        setRecommendation(null);
                      }}
                    >
                      Use This Price
                    </button>

                    {item.url && (
                      <p>
                        <a
                          href={item.url}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          View Product
                        </a>
                      </p>
                    )}
                  </div>
                ))}
              </div>

              <div className="comparison-result">
                <h3>Cheapest Platform</h3>

                {(() => {
                  const cheapest = livePrices.reduce((best, item) =>
                    Number(item.price) < Number(best.price) ? item : best,
                  );

                  return (
                    <>
                      <h2>
                        {String(cheapest.platform || "Store").toUpperCase()}
                      </h2>

                      <p>Lowest Price: {formatPrice(cheapest.price)}</p>
                    </>
                  );
                })()}
              </div>

              <p className="panel-subtitle">Last checked: {dateString}</p>
            </>
          )}
        </section>

        {/* PRICE STATISTICS */}

        <section className="stats-grid">
          <div className="stat-card">
            <TrendingDown size={22} />
            <p>Lowest Historical Price</p>
            <h2>{formatPrice(history?.lowest_price)}</h2>
          </div>

          <div className="stat-card">
            <TrendingUp size={22} />
            <p>Highest Historical Price</p>
            <h2>{formatPrice(history?.highest_price)}</h2>
          </div>

          <div className="stat-card">
            <Activity size={22} />
            <p>Average Historical Price</p>
            <h2>{formatPrice(history?.average_price)}</h2>
          </div>

          <div className="stat-card">
            <RefreshCw size={22} />
            <p>Price Trend</p>
            <h2>{history?.trend || "—"}</h2>
          </div>
        </section>

        {/* PRICE HISTORY CHART */}

        <section className="panel chart-panel">
          <div className="panel-heading">
            <div>
              <h2>Price History</h2>

              <p className="panel-subtitle">Historical prices for {product}</p>
            </div>

            <button className="secondary-button" onClick={loadHistory}>
              <RefreshCw size={16} />
              Refresh
            </button>
          </div>

          <div className="chart" style={{ height: 300 }}>
            {chartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />

                  <Line
                    type="monotone"
                    dataKey="price"
                    stroke="#635bff"
                    strokeWidth={3}
                    dot={{ r: 4 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <p className="empty-message">No price history available.</p>
            )}
          </div>
        </section>

        {/* SELLER COMPARISON */}

        <section className="dashboard-grid lower-grid">
          <div className="panel">
            <h2>Seller Comparison</h2>

            <p className="panel-subtitle">Enter prices for the same product.</p>

            <label>Amazon Price (₹)</label>

            <input
              type="number"
              min="1"
              value={amazonPrice}
              onChange={(e) => {
                setAmazonPrice(e.target.value);
                setComparison(null);
              }}
              placeholder="Enter Amazon price"
            />

            <label>Flipkart Price (₹)</label>

            <input
              type="number"
              min="1"
              value={flipkartPrice}
              onChange={(e) => {
                setFlipkartPrice(e.target.value);
                setComparison(null);
              }}
              placeholder="Enter Flipkart price"
            />

            <button
              className="primary-button"
              onClick={compareSellers}
              disabled={
                !product.trim() ||
                Number(amazonPrice) <= 0 ||
                Number(flipkartPrice) <= 0
              }
            >
              Compare Sellers
            </button>

            {comparison && (
              <div className="comparison-result">
                <p>Cheapest Seller</p>

                <h2>{comparison.cheapest_seller}</h2>

                <p>Lowest Price: {formatPrice(comparison.lowest_price)}</p>

                <p>Potential Savings: {formatPrice(comparison.savings)}</p>

                <p>{comparison.recommendation}</p>
              </div>
            )}
          </div>

          {/* EXPLAINABLE AI */}

          <div className="panel">
            <h2>Why This Prediction?</h2>

            <p className="panel-subtitle">
              Understand the factors influencing the prediction.
            </p>

            {explainability?.top_factors?.length > 0 ? (
              <div className="factors">
                {explainability.top_factors.map((factor, index) => (
                  <div className="factor" key={index}>
                    <span>{factor.feature}</span>

                    <strong>
                      {Number(factor.contribution).toLocaleString("en-IN", {
                        maximumFractionDigits: 2,
                      })}
                    </strong>
                  </div>
                ))}
              </div>
            ) : (
              <p className="empty-message">
                Run an analysis to view prediction factors.
              </p>
            )}
          </div>
        </section>

        <footer>
          <p>PriceWise | E-Commerce Price Intelligence Project</p>

          <p>Predictions are estimates based on the training dataset.</p>
        </footer>
      </main>
    </div>
  );
}

export default App;
