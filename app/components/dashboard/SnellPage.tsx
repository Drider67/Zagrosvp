/* ZagrosVP - Snell Dashboard Page
 * Strictly standard snell-server config: listen, psk, ipv6, obfs (off/http/tls)
 */

import React, { useState, useEffect } from "react";
import { Container, Row, Col, Button, Card, CardHeader, CardBody, Alert, Form, FormGroup, Label } from "react-bootstrap";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { useToast } from "react-hot-toast";

// Types
interface SnellConfig {
  listen: string;
  psk: string;
  ipv6: boolean;
  obfs: "off" | "http" | "tls";
}

interface SnellPeer {
  name: string;
  connected: boolean;
}

// Mock API hook
const useSnellAPI = () => {
  const [config, setConfig] = useState<SnellConfig>({
    listen: "0.0.0.0:5000",
    psk: "",
    ipv6: false,
    obfs: "off",
  });

  const [peers, setPeers] = useState<SnellPeer[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchConfig = async () => {
    setLoading(true);
    try {
      // const res = await fetch("/api/snell/config", { credentials: "include" });
      // const data = await res.json();
      // setConfig(data.config);
    } catch (e) {
      setError("Failed to load config");
    } finally {
      setLoading(false);
    }
  };

  const updateConfig = async (newConfig: SnellConfig) => {
    setLoading(true);
    try {
      // const res = await fetch("/api/snell/config", {
      //   method: "PUT",
      //   headers: { "Content-Type": "application/json" },
      //   body: JSON.stringify(newConfig),
      //   credentials: "include",
      // });
      // if (res.ok) {
      //   setConfig(newConfig);
      // }
    } catch (e) {
      setError("Failed to update config");
    } finally {
      setLoading(false);
    }
  };

  const generatePSK = () => {
    const newPSK = Math.random().toString(36).substring(2, 18);
    // setConfig(prev => ({ ...prev, psk: newPSK }));
    // const res = await fetch("/api/snell/set-psk", { ... });
    return newPSK;
  };

  const rotatePSK = async () => {
    setLoading(true);
    try {
      // const res = await fetch("/api/snell/rotate-psk", {
      //   method: "POST",
      //   credentials: "include",
      // });
      // if (res.ok) {
      //   showToast(t("psk.rotated"), "success");
      // }
    } catch (e) {
      setError("Failed to rotate PSK");
    } finally {
      setLoading(false);
    }
  };

  return { config, peers, loading, error, fetchConfig, updateConfig, generatePSK, rotatePSK };
};

// ============================================
// SnellPage Component
// ============================================

export const SnellPage: React.FC = () => {
  const { t } = useTranslation();
  const { toast } = useToast();
  const navigate = useNavigate();
  const { config, loading, error, fetchConfig, updateConfig, generatePSK, rotatePSK } = useSnellAPI();

  return (
    <Container fluid>
      <Row className="mb-4">
        <Col md={8} lg={6}>
          <h1 className="page-title">
            <FontAwesomeIcon icon="internet-explorer" className="me-2" />{t("snell.title")}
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

      {error && <Alert variant="danger">{error}</Alert>}

      <Card>
        <CardHeader>
          <h5 className="card-title">{t("snell.config")}</h5>
        </CardHeader>
        <CardBody>
          <Form onSubmit={(e) => {
            e.preventDefault();
            const formData = new FormData(e.target as HTMLFormElement);
            const newConfig: SnellConfig = {
              listen: formData.get("listen") as string,
              psk: formData.get("psk") as string,
              ipv6: formData.get("ipv6") === "on",
              obfs: (formData.get("obfs") as string) as "off" | "http" | "tls",
            };
            updateConfig(newConfig);
          }}>
            <FormGroup controlId="formListen">
              <Label component={null}>{t("snell.listen")}</Label>
              <Input type="text" name="listen" defaultValue={config.listen} />
            </FormGroup>

            <FormGroup controlId="formPsk">
              <Label component={null}>{t("snell.psk")}</Label>
              <Input type="text" name="psk" defaultValue={config.psk} />
              <Button type="button" variant="link" size="sm" onClick={() => {
                const newPSK = generatePSK();
                // In real implementation, update state and show new PSK
                toast.info(t("psk.generated", { psk: newPSK.substring(0, 8) + "..." }));
              }}>
                {t("snell.generate_psk")}
              </Button>
            </FormGroup>

            <FormGroup controlId="formObfs">
              <Label component={null}>{t("snell.obfs")}</Label>
              <Form.Check
                type="radio"
                inline
                name="obfs"
                defaultChecked={config.obfs === "off"}
                onChange={(e) => {/* setObfs("off") */}>
                {t("snell.obfs_off")}
              </Form.Check>
              <Form.Check
                type="radio"
                inline
                name="obfs"
                checked={config.obfs === "http"}
                onChange={(e) => {/* setObfs("http") */}>
                {t("snell.obfs_http")}
              </Form.Check>
              <Form.Check
                type="radio"
                inline
                name="obfs"
                checked={config.obfs === "tls"}
                onChange={(e) => {/* setObfs("tls") */}>
                {t("snell.obfs_tls")}
              </Form.Check>
            </FormGroup>

            <Button type="submit" variant="primary">
              {t("general.save")}
            </Button>
          </Form>
        </CardBody>
      </Card>

      {/* Peers Section */}
      <Card mt-4>
        <CardHeader>
          <h5 className="card-title">{t("snell.peers", { count: peers.length })}</h5>
        </CardHeader>
        <CardBody>
          {peers.length === 0 ? (
            <p className="text-muted">{t("general.no_peers")}</p>
          ) : (
            <div className="table-responsive">
              <table className="table table-hover mb-0">
                <thead>
                  <tr>
                    <th>{t("general.name")}</th>
                    <th>{t("general.status")}</th>
                    <th>{t("general.data_transferred")}</th>
                    <th>{t("general.actions")}</th>
                  </tr>
                </thead>
                <tbody>
                  {peers.map((peer, index) => (
                    <tr key={index}>
                      <td>{peer.name}</td>
                      <td>
                        <FontAwesomeIcon
                          icon={peer.connected ? faCheck : faTimes}
                          size="xs"
                          className={peer.connected ? "text-success" : "text-danger"}
                        />
                      </td>
                      <td>{t("general.calculating")}</td>
                      <td>
                        <FontAwesomeIcon icon="pencil" size="xs" title={t("general.edit")} className="me-1" />
                        <FontAwesomeIcon icon="trash" size="xs" title={t("general.delete")} className="text-danger" />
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

// Translations (would be provided by i18next)
const snellTranslations = {
  title: "Snell Relay",
  config: "Configuration",
  generate_psk: "Generate PSK",
  psk_rotated: "PSK rotated successfully",
  psk: "Pre-Shared Key",
  obfs: "Obfuscation",
  obfs_off: "Off",
  obfs_http: "HTTP",
  obfs_tls: "TLS",
};