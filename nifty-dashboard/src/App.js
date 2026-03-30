import React, { useEffect, useState } from "react";

function App() {

  const [data, setData] = useState(null);

  useEffect(() => {

    const fetchData = () => {
      fetch("http://127.0.0.1:5000/data")
        .then(res => res.json())
        .then(data => setData(data))
        .catch(err => console.error(err));
    };

    fetchData();
    const interval = setInterval(fetchData, 5000);

    return () => clearInterval(interval);

  }, []);

  // ✅ DOWNLOAD FUNCTION
  const downloadReport = () => {
    window.open("http://127.0.0.1:5000/export", "_blank");
  };

  if (!data) return <h2 style={{ color: "white" }}>Loading...</h2>;

  const report = data.report || { trades: [], total_pnl: 0 };

  const pnlColor = report.total_pnl >= 0 ? "#22c55e" : "#ef4444";

  return (
    <div style={{
      display: "flex",
      flexDirection: "column",
      height: "100vh",
      background: "#0f172a",
      color: "white"
    }}>

      {/* TOP SECTION */}
      <div style={{ display: "flex", flex: 1 }}>

        {/* LEFT PANEL */}
        <div style={{
          width: "35%",
          padding: "20px",
          borderRight: "1px solid #1e293b"
        }}>

          <h2>⚡ Trade Engine</h2>

          <h1>₹ {data.price}</h1>
          <p>ATM: {data.atm}</p>

          {/* SIGNAL */}
          <h2 style={{
            color: data.signal.includes("CALL") ? "#22c55e" :
                   data.signal.includes("PUT") ? "#ef4444" : "#facc15",
            background: "#1e293b",
            padding: "10px",
            borderRadius: "10px"
          }}>
            {data.signal}
          </h2>

     

          <hr />

          <p><b>Entry:</b> {data.entry || "-"}</p>
          <p><b>SL:</b> {data.sl || "-"}</p>
          <p><b>Target1:</b> {data.target1 || "-"}</p>
          <p><b>Target2:</b> {data.target2 || "-"}</p>

        </div>

        {/* RIGHT PANEL - CHART */}
        <div style={{ width: "65%" }}>
        <iframe
          title="NIFTY Chart"
          src="https://s.tradingview.com/widgetembed/?symbol=INDEX:NIFTY&interval=5&theme=dark"
          width="100%"
          height="100%"
          frameBorder="0"
        />
        </div>

      </div>

      {/* BOTTOM PANEL - TRADE HISTORY */}
      <div style={{
        height: "35%",
        padding: "15px",
        borderTop: "1px solid #1e293b",
        overflowY: "auto"
      }}>

        <h2>📊 Trade History</h2>
        <div className="d-flex  mb-3">

        <h3 style={{ color: pnlColor }}>
          Total P&L: ₹ {report.total_pnl}
        </h3>
     {/* DOWNLOAD BUTTON */}
          <button
            onClick={downloadReport}
            style={{
              marginTop: "15px",
              padding: "10px 15px",
              background: "#22c55e",
              border: "none",
              borderRadius: "8px",
              color: "white",
              fontWeight: "bold",
              cursor: "pointer",
             
            }}
          >
            📥 Download Report
          </button>

          </div>
        <table style={{
          width: "100%",
          borderCollapse: "collapse",
          marginTop: "10px"
        }}>
          <thead>
            <tr style={{ background: "#1e293b" }}>
              <th>Entry</th>
              <th>Exit</th>
              <th>P&L</th>
              <th>Reason</th>
            </tr>
          </thead>

          <tbody>
            {report.trades.length === 0 ? (
              <tr>
                <td colSpan="4" style={{ padding: "10px" }}>
                  No trades yet
                </td>
              </tr>
            ) : (
              report.trades.map((trade, i) => (
                <tr key={i} style={{
                  textAlign: "center",
                  borderBottom: "1px solid #1e293b"
                }}>
                  <td>{trade.entry}</td>
                  <td>{trade.exit || "-"}</td>
                  <td style={{
                    color: trade.pnl >= 0 ? "#22c55e" : "#ef4444"
                  }}>
                    {trade.pnl}
                  </td>
                  <td>{trade.reason}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>

      </div>

    </div>
  );
}

export default App;