import React, { useState, useEffect } from "react";
import axios from "axios";

const DEFAULT_INTERMEDIARIES = [
    "WhatsApp", "Google", "Facebook", "Twitter", "Instagram", "Telegram", "Other"
];

function App() {
    // Scroll handlers
    const scrollToBottom = () => {
        window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
    };
    const scrollToTop = () => {
        window.scrollTo({ top: 0, behavior: "smooth" });
    };

    // State variables
    const [caseName, setCaseName] = useState("");
    const [firNumber, setFirNumber] = useState("");
    const [description, setDescription] = useState("");
    const [uploads, setUploads] = useState([{ intermediary: "", remarks: "", file: null }]);
    const [caseLocked, setCaseLocked] = useState(false);
    const [activeTab, setActiveTab] = useState("allcases");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);
    const [analysisStatus, setAnalysisStatus] = useState("idle");
    const [analysisResult, setAnalysisResult] = useState(null);
    const [currentCase, setCurrentCase] = useState(null);
    const [loadingExcel, setLoadingExcel] = useState(false);
    const [loadingTsp, setLoadingTsp] = useState(false);
    const [selectedFiles, setSelectedFiles] = useState([]);
    const [allCases, setAllCases] = useState([]);
    const [intermediaries, setIntermediaries] = useState(DEFAULT_INTERMEDIARIES);

    const allUploadsValid = uploads.every(row => row.intermediary && row.remarks && row.file);

    // Converts UTC ISO string or Date to IST formatted string
    function utcToIst(utcString) {
        if (!utcString) return "";
        const date = new Date(utcString);
        if (isNaN(date)) return utcString;
        const istOffsetMs = 5.5 * 60 * 60 * 1000;
        const istDate = new Date(date.getTime() + istOffsetMs);
        return istDate.toLocaleString("en-IN", { hour12: false }) + " IST";
    }

    const fetchAllCases = async() => {
        try {
            const res = await axios.get("/api/cases");
            setAllCases(res.data);
        } catch (error) {
            setMessage("Failed to fetch cases.");
        }
    };

    useEffect(() => {
        fetchAllCases();
    }, []);

    const handleFileCheckbox = (fileIdx) => {
        setSelectedFiles(prev =>
            prev.includes(fileIdx) ? prev.filter(idx => idx !== fileIdx) : [...prev, fileIdx]
        );
    };

    const handleUploadChange = (idx, field, value) => {
        setUploads(prev => prev.map((row, i) => (i === idx ? {...row, [field]: value } : row)));
    };
    const addUploadRow = () => setUploads(prev => [...prev, { intermediary: "", remarks: "", file: null }]);
    const removeUploadRow = idx => setUploads(prev => prev.filter((_, i) => i !== idx));

    // Updated: Return the new case ID after save
    const handleSaveCase = async() => {
        if (!firNumber || !caseName) {
            setMessage("FIR/Case number and Case name are required.");
            return null;
        }
        if (!allUploadsValid) {
            setMessage("Please fill all upload fields and select files.");
            return null;
        }
        setLoading(true);
        setMessage("");
        try {
            const formData = new FormData();
            formData.append("fir_number", firNumber);
            formData.append("case_name", caseName);
            formData.append("description", description);
            uploads.forEach(upload => {
                formData.append("intermediaries", upload.intermediary);
                formData.append("remarks", upload.remarks);
                if (upload.file) {
                    formData.append("files", upload.file);
                }
            });
            const res = await axios.post("/api/cases", formData, {
                headers: { "Content-Type": "multipart/form-data" }
            });
            setMessage(res.data.message || "Case saved successfully.");
            setCaseLocked(true);
            setCurrentCase(res.data.case_id);
            fetchAllCases();
            setActiveTab("analysis");
            return res.data.case_id;
        } catch (error) {
            setMessage("Failed to save case.");
            return null;
        } finally {
            setLoading(false);
        }
    };

    // Use the returned case ID to trigger analysis
    const handleSaveAndAnalyze = async() => {
        const caseID = await handleSaveCase();
        if (!caseID) return;

        setAnalysisStatus("loading");
        setLoading(true);
        try {
            const res = await axios.post(`/api/analyze/${caseID}`);
            setAnalysisResult(res.data);
            setAnalysisStatus("success");
            setActiveTab("analysis");
        } catch (error) {
            setMessage("Failed to analyze case.");
            setAnalysisStatus("error");
        } finally {
            setLoading(false);
        }
    };

    const handleDownload = async(type) => {
        if (!currentCase) {
            setMessage("Select a case first.");
            return;
        }
        if (type === "excel") {
            setLoadingExcel(true);
            try {
                const res = await axios.get(`/api/download_report/${currentCase}`, { responseType: "blob" });
                const url = window.URL.createObjectURL(new Blob([res.data]));
                const link = document.createElement("a");
                link.href = url;
                link.setAttribute("download", `case_${currentCase}_IP_Report.xlsx`);
                document.body.appendChild(link);
                link.click();
                link.remove();
                setMessage("Download started for selected files!");
            } catch {
                setMessage("Failed to download Excel report.");
            } finally {
                setLoadingExcel(false);
            }
        }
        if (type === "tsp") {
            setLoadingTsp(true);
            try {
                const res = await axios.get(`/api/download_tsp_request/${currentCase}`, { responseType: "blob" });
                const url = window.URL.createObjectURL(new Blob([res.data]));
                const link = document.createElement("a");
                link.href = url;
                link.setAttribute("download", `case_${currentCase}_TSP_Request.docx`);
                document.body.appendChild(link);
                link.click();
                link.remove();
                setMessage("TSP download started!");
            } catch {
                setMessage("Failed to download TSP request.");
            } finally {
                setLoadingTsp(false);
            }
        }
    };

    const handleStartNewCase = () => {
        setCaseName("");
        setFirNumber("");
        setDescription("");
        setUploads([{ intermediary: "", remarks: "", file: null }]);
        setCaseLocked(false);
        setAnalysisResult(null);
        setAnalysisStatus("idle");
        setCurrentCase(null);
        setActiveTab("case");
        setMessage("");
    };

    return ( <
        div style = {
            { position: "relative", minHeight: "100vh", background: "#f7f7f7", padding: 24 }
        } >
        <
        h1 style = {
            { textAlign: "center", marginBottom: 24 }
        } > Intermediary IP Address Dashboard < /h1>

        { /* Tabs */ } <
        div style = {
            {
                display: "flex",
                gap: 16,
                marginBottom: 24,
                padding: 16,
                borderBottom: "1px solid #ccc"
            }
        } >
        <
        button onClick = {
            () => setActiveTab("allcases")
        }
        style = {
            {
                fontWeight: activeTab === "allcases" ? "bold" : "normal",
                borderBottom: activeTab === "allcases" ? "2px solid blue" : "none",
                background: "none",
                border: "none",
                cursor: "pointer"
            }
        } >
        All Cases <
        /button> <
        button onClick = {
            () => setActiveTab("case")
        }
        style = {
            {
                fontWeight: activeTab === "case" ? "bold" : "normal",
                borderBottom: activeTab === "case" ? "2px solid blue" : "none",
                background: "none",
                border: "none",
                cursor: "pointer"
            }
        } >
        Case Details <
        /button> <
        button onClick = {
            () => setActiveTab("analysis")
        }
        style = {
            {
                fontWeight: activeTab === "analysis" ? "bold" : "normal",
                borderBottom: activeTab === "analysis" ? "2px solid blue" : "none",
                background: "none",
                border: "none",
                cursor: "pointer"
            }
        } >
        Analysis <
        /button> <
        button onClick = {
            () => setActiveTab("downloads")
        }
        style = {
            {
                fontWeight: activeTab === "downloads" ? "bold" : "normal",
                borderBottom: activeTab === "downloads" ? "2px solid blue" : "none",
                background: "none",
                border: "none",
                cursor: "pointer"
            }
        } >
        Downloads <
        /button> < /
        div >

        { /* All Cases Tab */ } {
            activeTab === "allcases" && ( <
                    div style = {
                        { textAlign: "center", marginTop: 32 }
                    } >
                    <
                    h2 > All Cases < /h2> {
                    allCases.length === 0 ? ( <
                        p > No cases found. < /p>
                    ) : ( <
                        ul style = {
                            { listStyle: "none", padding: 0 }
                        } > {
                            allCases.map(c => ( <
                                li key = { c.id }
                                style = {
                                    { marginBottom: 12, cursor: "pointer", borderBottom: "1px solid #ddd", paddingBottom: 8 }
                                }
                                onClick = {
                                    () => {
                                        setCurrentCase(c.id);
                                        setActiveTab("case");
                                        setCaseName(c.case_name);
                                        setFirNumber(c.fir_number);
                                        setDescription(c.description);
                                        setCaseLocked(true);
                                        setMessage("");
                                    }
                                } >
                                <
                                b > { c.case_name } < /b> (FIR: {c.fir_number}) - {c.upload_count} uploads < /
                                li >
                            ))
                        } <
                        /ul>
                    )
                } <
                button onClick = { handleStartNewCase }
            style = {
                    { marginTop: 24, padding: "8px 16px", cursor: "pointer" }
                } >
                Create New Case <
                /button> < /
            div >
        )
    }

    { /* Case Details Tab */ } {
        activeTab === "case" && ( <
                div style = {
                    { maxWidth: 600, margin: "0 auto" }
                } >
                <
                h2 > Create New Case < /h2> <
                label >
                FIR / Case no.:
                <
                input type = "text"
                placeholder = "Enter FIR / Case number"
                value = { firNumber }
                onChange = { e => setFirNumber(e.target.value) }
                disabled = { caseLocked }
                style = {
                    { width: "100%", padding: 8, margin: "8px 0", boxSizing: "border-box" }
                }
                /> < /
                label > <
                label >
                Case name:
                <
                input type = "text"
                placeholder = "Enter case name"
                value = { caseName }
                onChange = { e => setCaseName(e.target.value) }
                disabled = { caseLocked }
                style = {
                    { width: "100%", padding: 8, margin: "8px 0", boxSizing: "border-box" }
                }
                /> < /
                label > <
                label >
                Description:
                <
                textarea placeholder = "Enter case description"
                value = { description }
                onChange = { e => setDescription(e.target.value) }
                disabled = { caseLocked }
                style = {
                    { width: "100%", padding: 8, margin: "8px 0", boxSizing: "border-box" }
                }
                rows = { 4 }
                /> < /
                label >

                <
                h3 > Upload Records < /h3> {
                uploads.map((row, idx) => ( <
                        div key = { idx }
                        style = {
                            { display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }
                        } >
                        <
                        select value = { row.intermediary }
                        onChange = { e => handleUploadChange(idx, "intermediary", e.target.value) }
                        disabled = { caseLocked }
                        style = {
                            { flex: 1, padding: 8 }
                        } >
                        <
                        option value = "" > Select Intermediary < /option> {
                        intermediaries.map((name, i) => ( <
                            option key = { i }
                            value = { name } > { name } <
                            /option>
                        ))
                    } <
                    /select> <
                    input type = "text"
                    placeholder = "Remarks"
                    value = { row.remarks }
                    onChange = { e => handleUploadChange(idx, "remarks", e.target.value) }
                    disabled = { caseLocked }
                    style = {
                        { flex: 2, padding: 8 }
                    }
                    /> <
                    input type = "file"
                    onChange = { e => handleUploadChange(idx, "file", e.target.files[0]) }
                    disabled = { caseLocked }
                    style = {
                        { flex: 2 }
                    }
                    /> {!caseLocked && ( <
                    button onClick = {
                        () => removeUploadRow(idx)
                    }
                    style = {
                        { cursor: "pointer" }
                    } > ✖
                    <
                    /button>
                )
            } <
            /div>
    ))
} {
    !caseLocked && ( <
        button onClick = { addUploadRow }
        style = {
            { marginBottom: 16, cursor: "pointer" }
        } >
        +
        <
        /button>
    )
}

<
div style = {
        { display: "flex", gap: 16 }
    } >
    <
    button onClick = { handleSaveCase }
disabled = { loading || caseLocked }
style = {
        { flex: 1, padding: "12px", cursor: "pointer" }
    } > { loading ? "Saving..." : "Save Case Only" } <
    /button> <
button onClick = { handleSaveAndAnalyze }
disabled = { loading || caseLocked }
style = {
        { flex: 1, padding: "12px", cursor: "pointer", backgroundColor: "#1976d2", color: "white", border: "none" }
    } > { loading ? "Saving & Analyzing..." : "Save & Analyze" } <
    /button> < /
div > {
    message && < p style = {
        { marginTop: 16, color: "red" }
    } > { message } < /p>} < /
    div >
)
}

{ /* Analysis Tab */ } {
    activeTab === "analysis" && ( <
            div style = {
                { maxWidth: 800, margin: "0 auto" }
            } >
            <
            h2 > Analysis Results < /h2> {
            analysisStatus === "loading" && < p > Loading analysis... < /p>} {
            analysisStatus === "error" && < p style = {
                { color: "red" }
            } > Failed to load analysis. < /p>} {
            analysisStatus === "success" && analysisResult && analysisResult.length > 0 && ( <
                table style = {
                    { width: "100%", borderCollapse: "collapse" }
                } >
                <
                thead style = {
                    { backgroundColor: "#f5f5f5" }
                } >
                <
                tr > {
                    Object.keys(analysisResult[0]).map((key, idx) => ( <
                        th key = { idx }
                        style = {
                            { border: "1px solid #ddd", padding: 8, textAlign: "left" }
                        } > { key } <
                        /th>
                    ))
                } <
                /tr> < /
                thead > <
                tbody > {
                    analysisResult.map((row, idx) => ( <
                        tr key = { idx } > {
                            Object.values(row).map((val, i) => ( <
                                td key = { i }
                                style = {
                                    { border: "1px solid #ddd", padding: 8 }
                                } > { val } <
                                /td>
                            ))
                        } <
                        /tr>
                    ))
                } <
                /tbody> < /
                table >
            )
        } {
            analysisStatus === "success" && (!analysisResult || analysisResult.length === 0) && ( <
                p > No analysis data available. < /p>
            )
        } <
        /div>
)
}

{ /* Downloads Tab */ } {
    activeTab === "downloads" && ( <
        div style = {
            { textAlign: "center" }
        } >
        <
        h2 > Downloads < /h2> {
        currentCase ? ( <
            div style = {
                { display: "flex", justifyContent: "center", gap: 32, marginTop: 32 }
            } >
            <
            div style = {
                {
                    background: "#fafafa",
                    border: "1px solid #ddd",
                    borderRadius: 8,
                    padding: 24,
                    minWidth: 320,
                    maxWidth: 400
                }
            } >
            <
            h3 style = {
                { marginBottom: 16 }
            } > Download IP Log < /h3> <
            div style = {
                {
                    textAlign: "left",
                    maxHeight: 200,
                    overflowY: "auto",
                    border: "1px solid #eee",
                    borderRadius: 4,
                    padding: 8,
                    marginBottom: 16
                }
            } > {
                uploads.map((row, idx) => ( <
                    div key = { idx }
                    style = {
                        { display: "flex", alignItems: "center", marginBottom: 8 }
                    } >
                    <
                    input type = "checkbox"
                    checked = { selectedFiles.includes(idx) }
                    onChange = {
                        () => handleFileCheckbox(idx)
                    }
                    id = { `file-checkbox-${idx}` }
                    /> <
                    label htmlFor = { `file-checkbox-${idx}` }
                    style = {
                        { marginLeft: 8, cursor: "pointer" }
                    } >
                    <
                    b > { row.remarks || "Untitled file" } < /b>{" "} {
                    row.intermediary && < span style = {
                        { color: "#888", marginLeft: 6 }
                    } > ({ row.intermediary }) < /span>} < /
                    label > <
                    /div>
                ))
            } <
            /div> <
            button style = {
                {
                    backgroundColor: "#2e7d32",
                    color: "white",
                    padding: "12px 24px",
                    border: "none",
                    borderRadius: "4px",
                    fontSize: "16px",
                    cursor: "pointer",
                    width: "100%"
                }
            }
            onClick = {
                () => handleDownload("excel")
            }
            disabled = { loadingExcel || loadingTsp || selectedFiles.length === 0 } > { loadingExcel ? "Downloading..." : "Download Selected IPs (Excel)" } <
            /button> < /
            div > <
            div style = {
                {
                    background: "#fafafa",
                    border: "1px solid #ddd",
                    borderRadius: 8,
                    padding: 24,
                    minWidth: 320,
                    maxWidth: 400
                }
            } >
            <
            h3 style = {
                { marginBottom: 16 }
            } > Download Request to TSP(s) < /h3> <
            button style = {
                {
                    backgroundColor: "#2e7d32",
                    color: "white",
                    padding: "12px 24px",
                    border: "none",
                    borderRadius: "4px",
                    fontSize: "16px",
                    cursor: "pointer",
                    width: "100%"
                }
            }
            onClick = {
                () => handleDownload("tsp")
            }
            disabled = { loadingExcel || loadingTsp } > { loadingTsp ? "Downloading..." : "Generate File" } <
            /button> < /
            div > <
            /div>
        ) : ( <
            p >
            Go to the "All Cases"
            tab and select a
            case to analyze first. <
            /p>
        )
    } {
        message && < p style = {
            { marginTop: 24 }
        } > { message } < /p>} < /
        div >
    )
}

{ /* Scroll buttons */ } <
div style = {
        {
            position: "fixed",
            right: 24,
            bottom: 100,
            zIndex: 1000,
            display: "flex",
            flexDirection: "column",
            gap: 12
        }
    } >
    <
    button onClick = { scrollToBottom }
style = {
    {
        background: "#1976d2",
        color: "#fff",
        border: "none",
        borderRadius: "50%",
        width: 48,
        height: 48,
        fontSize: 24,
        cursor: "pointer",
        boxShadow: "0 2px 8px rgba(0,0,0,0.15)"
    }
}
title = "Scroll to bottom" > ↓
    <
    /button> <
button onClick = { scrollToTop }
style = {
    {
        background: "#1976d2",
        color: "#fff",
        border: "none",
        borderRadius: "50%",
        width: 48,
        height: 48,
        fontSize: 24,
        cursor: "pointer",
        boxShadow: "0 2px 8px rgba(0,0,0,0.15)"
    }
}
title = "Scroll to top" > ↑
    <
    /button> < /
div > <
    /div>
);
}

export default App;