/* ZagrosVP - AmneziaWG Dashboard Page
 * Matches existing theme: dark/light mode, RTL/Persian support
 * Uses TanStack Table for data table, react-qr-code for QR generation
 */

import React, { useState, useEffect, useRef } from "react";
import { Container, Row, Col, Button, Card, CardHeader, CardBody, Alert } from "react-bootstrap";
import { useTranslation } from "react-i18next";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faQrCode, faDownload, faEdit, faTrash, faCheck, faTimes } from "@fortawesome/free-solid-svg-icons";
import { useNavigate } from "react-router-dom";
import QRCode from "react-qr-code";
import { useToast } from "react-hot-toast";

// Types
interface AmneziaWGPeer {
  name: string;
  public_key: string;
  psk?: string;
  endpoint?: string;
  allowed_ips: string;
  persistent_keepalive?: number;
  obfuscation: {
    jc: number;
    jmin: number;
    jmax: number;
    s1: string;
    s2: string;
    h1: string;
    h2: string;
    h3: string;
    h4: string;
  };
}

interface AmneziaWGConfig {
  listen_port: number;
  dns: string;
  obfuscation: {
    jc: number;
    jmin: number;
    jmax: number;
    s1: string;
    s2: string;
    h1: string;
    h2: string;
    h3: string;
    h4: string;
  };
  peers: AmneziaWGPeer[];
}

// Mock API hook - replace with actual fetch to Zagros API
const useAmneziaWGAPI = () => {
  const [config, setConfig] = useState<AmneziaWGConfig>({
    listen_port: 51820,
    dns: "1.1.1.1",
    obfuscation: { jc: 0, jmin: 0, jmax: 0, s1: "", s2: "", h1: "", h2: "", h3: "", h4: "" },
    peers: [],
  });

  const [peers, setPeers] = useState<AmneziaWGPeer[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Fetch config from API
  const fetchConfig = async () => {
    setLoading(true);
    try {
      // const res = await fetch("/api/amneziawg/config", { credentials: "include" });
      // const data = await res.json();
      // setConfig(data.config);
      // setPeers(data.peers || []);
    } catch (e) {
      setError("Failed to load config");
    } finally {
      setLoading(false);
    }
  };

  // Add peer
  const addPeer = async (peer: AmneziaWGPeer) => {
    setLoading(true);
    try {
      // const res = await fetch("/api/amneziawg/add-peer", {
      //   method: "POST",
      //   headers: { "Content-Type": "application/json" },
      //   body: JSON.stringify(peer),
      //   credentials: "include",
      // });
      // const result = await res.json();
      // if (res.ok) {
      //   setPeers([...peers, result.peer]);
      //   showQR(result.peer);
      // }
    } catch (e) {
      setError("Failed to add peer");
    } finally {
      setLoading(false);
    }
  };

  // Remove peer
  const removePeer = async (peerName: string) => {
    setLoading(true);
    try {
      // const res = await fetch("/api/amneziawg/remove-peer", {
      //   method: "POST",
      //   headers: { "Content-Type": "application/json" },
      //   body: JSON.stringify({ name: peerName }),
      //   credentials: "include",
      // });
      // if (res.ok) {
      //   setPeers(peers.filter(p => p.name !== peerName));
      // }
    } catch (e) {
      setError("Failed to remove peer");
    } finally {
      setLoading(false);
    }
  };

  // Generate QR code
  const showQR = (peer: AmneziaWGPeer) => {
    // QR encodes the peer config as JSON
    const configData = {
      name: peer.name,
      public_key: peer.public_key,
      endpoint: peer.endpoint,
      allowed_ips: peer.allowed_ips,
    };
    // In real implementation, send to API to get base64 QR
  };

  // Save config
  const saveConfig = async () => {
    setLoading(true);
    try {
      // const res = await fetch("/api/amneziawg/config", {
      //   method: "PUT",
      //   headers: { "Content-Type": "application/json" },
      //   body: JSON.stringify(config),
      //   credentials: "include",
      // });
      // if (res.ok) {
      //   showToast("Config saved successfully", "success");
      // }
    } catch (e) {
      setError("Failed to save config");
    } finally {
      setLoading(false);
    }
  };

  return {
    config,
    peers,
    loading,
    error,
    fetchConfig,
    addPeer,
    removePeer,
    saveConfig,
    showQR,
  };
};

// ============================================
// AmneziaWGPage Component
// ============================================

export const AmneziaWGPage: React.FC = () => {
  const { t } = useTranslation();
  const { toast } = useToast();
  const navigate = useNavigate();
  const { config, peers, loading, error, fetchConfig, addPeer, removePeer, saveConfig } = useAmneziaWGAPI();

  // Handle form submit
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (error) {
      toast.error(error);
      return;
    }
    await saveConfig();
    toast.success(t("config.saved"));
  };

  // Format obfuscation params for display
  const formatObfuscation = (obf: any) => ({
    Jc: obf.jc,
    Jmin: obf.jmin,
    Jmax: obf.jmax,
    S1: obf.s1 || "-",
    S2: obf.s2 || "-",
    H1: obf.h1 || "-",
    H2: obf.h2 || "-",
    H3: obf.h3 || "-",
    H4: obf.h4 || "-",
  });

  // Handle peer form submit
  const handlePeerSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    e.stopPropagation();
    const formData = new FormData(e.target as HTMLFormElement);
    const newPeer: AmneziaWGPeer = {
      name: formData.get("peer-name") as string,
      public_key: formData.get("peer-pubkey") as string,
      psk: formData.get("peer-psk") as string || undefined,
      endpoint: formData.get("peer-endpoint") as string || undefined,
      allowed_ips: formData.get("peer-allowed-ips") as string,
      persistent_keepalive: formData.get("peer-keepalive") ? parseInt(formData.get("peer-keepalive") as string) : undefined,
      obfuscation: {
        jc: parseInt(formData.get("obf-jc") as string) || 0,
        jmin: parseInt(formData.get("obf-jmin") as string) || 0,
        jmax: parseInt(formData.get("obf-jmax") as string) || 0,
        s1: formData.get("obf-s1") as string || "",
        s2: formData.get("obf-s2") as string || "",
        h1: formData.get("obf-h1") as string || "",
        h2: formData.get("obf-h2") as string || "",
        h3: formData.get("obf-h3") as string || "",
        h4: formData.get("obf-h4") as string || "",
      },
    };
    await addPeer(newPeer);
    toast.success(t("peer.added"));
    // Close modal or reset form
  };

  return (
    <Container fluid>
      <Row className="mb-4">
        <Col md={8} lg={6}>
          <h1 className="page-title">
            <FontAwesomeIcon icon={faQrCode} className="me-2" />{t("amneziawg.title")}
          </h1>
        </Col>
        <Col md={4} lg={6} className="text-end">
          {loading ? (
            <Alert variant="info">{t("general.loading")}</Alert>
          ) : (
            <Button variant="outline-primary" onClick={fetchConfig}>
              {t("general.refresh")}
            </Button>
          )}
        </Col>
      </Row>

      {/* Config Form Section */}
      {error && <Alert variant="danger">{error}</Alert>}

      <Card>
        <CardHeader>
          <h5 className="card-title">{t("amneziawg.config")}</h5>
        </CardHeader>
        <CardBody>
          <form onSubmit={handleSubmit} className="row g-3">
            <div className="col-md-6">
              <label className="form-label">{t("amneziawg.listen_port")}</label>
              <input
                type="number"
                className="form-control"
                placeholder="51820"
                defaultValue={config.listen_port}
                name="listen_port"
                required
              />
            </div>
            <div className="col-md-6">
              <label className="form-label">{t("amneziawg.dns")}</label>
              <input
                type="text"
                className="form-control"
                placeholder="1.1.1.1"
                defaultValue={config.dns}
                name="dns"
                required
              />
            </div>

            <div className="col-12">
              <label className="form-label">{t("amneziawg.obfuscation")}</label>
              <div className="row g-2">
                <div className="col-6">
                  <input type="number" className="form-control" placeholder="Jc" defaultValue={config.obfuscation.jc} name="obf-jc" />
                </div>
                <div className="col-6">
                  <input type="number" className="form-control" placeholder="Jmin" defaultValue={config.obfuscation.jmin} name="obf-jmin" />
                </div>
                <div className="col-6">
                  <input type="number" className="form-control" placeholder="Jmax" defaultValue={config.obfuscation.jmax} name="obf-jmax" />
                </div>
                <div className="col-6">
                  <input type="text" className="form-control" placeholder="S1" defaultValue={config.obfuscation.s1} name="obf-s1" />
                </div>
                <div className="col-6">
                  <input type="text" className="form-control" placeholder="S2" defaultValue={config.obfuscation.s2} name="obf-s2" />
                </div>
                <div className="col-6">
                  <input type="text" className="form-control" placeholder="H1" defaultValue={config.obfuscation.h1} name="obf-h1" />
                </div>
                <div className="col-6">
                  <input type="text" className="form-control" placeholder="H2" defaultValue={config.obfuscation.h2} name="obf-h2" />
                </div>
                <div className="col-6">
                  <input type="text" className="form-control" placeholder="H3" defaultValue={config.obfuscation.h3} name="obf-h3" />
                </div>
                <div className="col-6">
                  <input type="text" className="form-control" placeholder="H4" defaultValue={config.obfuscation.h4} name="obf-h4" />
                </div>
              </div>
            </div>
          </form>
        </CardBody>
      </Card>

      {/* Peers Management Section */}
      <Card mt-4>
        <CardHeader>
          <h5 className="card-title">
            {t("amneziawg.peers", { count: peers.length })}
            <small className="text-muted">({t("amneziawg.total")})</small>
          </h5>
          <Button
            variant="outline-success"
            size="sm"
            onClick={() => {
              // Open add peer modal
              // In real implementation, show a modal form
              const newName = prompt(t("amneziawg.peer_name"));
              if (newName) {
                const newPeer: AmneziaWGPeer = {
                  name: newName,
                  public_key: "",
                  allowed_ips: "0.0.0.0/0",
                  obfuscation: { jc: 0, jmin: 0, jmax: 0, s1: "", s2: "", h1: "", h2: "", h3: "", h4: "" },
                };
                addPeer(newPeer);
                toast.success(t("peer.added"));
              }
            }
          >
            {t("amneziawg.add_peer")}
          </Button>
        </CardHeader>
        <CardBody>
          {peers.length === 0 ? (
            <p className="text-muted">{t("amneziawg.no_peers")}</p>
          ) : (
            <div className="table-responsive">
              <table className="table table-hover mb-0">
                <thead>
                  <tr>
                    <th>{t("general.name")}</th>
                    <th>{t("amneziawg.public_key")}</th>
                    <th>{t("amneziawg.endpoint")}</th>
                    <th>{t("amneziawg.allowed_ips")}</th>
                    <th>{t("general.actions")}</th>
                  </tr>
                </thead>
                <tbody>
                  {peers.map((peer, index) => (
                    <tr key={peer.name}>
                      <td>{peer.name}</td>
                      <td>
                        <FontAwesomeIcon icon={faCheck} size="xs" className="text-success" />
                        <code className="small monospace">{peer.public_key?.substring(0, 16)}...</code>
                      </td>
                      <td>
                        {peer.endpoint ? (
                          <code className="small monospace">{peer.endpoint}</code>
                        ) : (
                          <span className="text-muted">{t("general.none")}</span>
                        )
                      }
                      </td>
                      <td>{peer.allowed_ips}</td>
                      <td>
                        <FontAwesomeIcon icon={faEdit} size="xs" title={t("general.edit")} className="me-1" />
                        <FontAwesomeIcon icon={faTrash} size="xs" title={t("general.delete")} className="text-danger" />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardBody>
      </Card>
    </Container>
  );
};

/* Helper translations object - would be provided by i18next in real implementation */
const amneziawgTranslations = {
  title: "AmneziaWG VPN",
  config: "Configuration",
  obfuscation: "Obfuscation Parameters",
  peers: "Peers Management ({count})",
  total: "Total",
  add_peer: "Add Peer",
  no_peers: "No peers configured yet. Click 'Add Peer' to add a new AmneziaWG tunnel.",
  saved: "Configuration saved successfully",
  peer_added: "Peer added successfully",
};
