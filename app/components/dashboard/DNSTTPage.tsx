/* ZagrosVP - DNSTT Dashboard Page
 * DNS tunnel driver with key management and NS record guide
 */

import React, { useState, useEffect } from "react";
import { Container, Row, Col, Button, Card, CardHeader, CardBody, Alert, Form, FormGroup, Label, Input } from "react-bootstrap";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { useToast } from "react-hot-toast";

// Types
interface DNSTTConfig {
  pubkey: string;
  privkey: string;
  listen_port: number;
  tun_device: string;
  upstream_dns: string;
  tld: string;
}

interface DNSTTKeyManagement {
  action: "generate" | "regenerate" | "get";
  newPubkey?: string;
  newPrivkey?: string;
}

// Mock API hook
const useDNSTTAPI = () => {
  const [config, setConfig] = useState<DNSTTConfig>({
    pubkey: "",
    privkey: "",
    listen_port: 5353,
    tun_device: "dnstt0",
    upstream_dns: "8.8.8.8",
    tld: "zon",
  });

  const [keyStatus, setKeyStatus] = useState<{ action: string; message: string }>({
    action: "not-generated",
    message: "Keys not yet generated",
  });

  const [nsGuide, setNsGuide] = useState<string>("");

  const generateKeys = async (action: "generate" | "regenerate") => {
    setKeyStatus({ action, message: "Generating keys..." });
    try {
      // const res = await fetch(`/api/dnstt/manage-keys?action=${action}`, {
      //   credentials: "include",
      // });
      // const data = await res.json();
      // setConfig(data.config);
      // setKeyStatus(data.status);
      // setNsGuide(data.ns_guide);
      setKeyStatus({
        action,
        message: `Keys ${action === "generate" ? "generated" : "regenerated"} successfully`,
      });
    } catch (e) {
      setKeyStatus({ action, message: "Failed to generate keys" });
    }
  };

  const getKeys = async () => {
    setKeyStatus({ action: "get", message: "Retrieving keys..." });
    try {
      // const res = await fetch("/api/dnstt/manage-keys?action=get", {
      //   credentials: "include",
      // });
      // const data = await res.json();
      // setConfig(data.config);
      // setKeyStatus(data.status);
      setKeyStatus({ action: "get", message: "Keys retrieved" });
    } catch (e) {
      setKeyStatus({ action: "get", message: "Failed to retrieve keys" });
    }
  };

  const updateConfig = async (newConfig: DNSTTConfig) => {
    setLoading(true);
    try {
      // const res = await fetch("/api/dnstt/config", {
      //   method: "PUT",
      //   headers: { "Content-Type": "application/json" },
      //   body: JSON.stringify(newConfig),
      //   credentials: "include",
      // });
      // if (res.ok) {
      //   setConfig(newConfig);
      // }
    } catch (e) {
      // setError("Failed to update config");
    } finally {
      setLoading(false);
    }
  };

  return { config, keyStatus, nsGuide, generateKeys, getKeys, updateConfig };
};

// ============================================
// DNSTTPage Component
// ============================================

export const DNSTTPage: React.FC = () => {
  const { t } = useTranslation();
  const { toast } = useToast();
  const navigate = useNavigate();
  const { config, keyStatus, nsGuide, generateKeys, getKeys } = useDNSTTAPI();

  return (
    <Container fluid>
      <Row className="mb-4">
        <Col md={8} lg={6}>
          <h1 className="page-title">
            <FontAwesomeIcon icon="dns" className="me-2" />{t("dnstt.title")}
          </h1>
        </Col>
        <Col md={4} lg={6} className="text-end">
          <Button variant="outline-primary" onClick={generateKeys}>
            {t("dnstt.generate_keys")}
          </Button>
        </Col>
      </Row>

      {keyStatus.action !== "not-generated" && <Alert variant="info">{keyStatus.message}</Alert>}

      <Card>
        <CardHeader>
          <h5 className="card-title">{t("dnstt.config")}</h5>
        </CardHeader>
        <CardBody>
          <Form>
            <FormGroup controlId="formPubkey">
              <Label component={null}>{t("dnstt.public_key")}</Label>
              <Input type="text" defaultValue={config.pubkey} readOnly />
              <Button type="button" variant="link" size="sm" onClick={getKeys}>
                {t("dnstt.get_keys")}
              </Button>
            </FormGroup>

            <FormGroup controlId="formPort">
              <Label component={null}>{t("dnstt.listen_port")}</Label>
              <Input type="number" defaultValue={config.listen_port} name="listen_port" />
            </FormGroup>

            <FormGroup controlId="formTun">
              <Label component={null}>{t("dnstt.tun_device")}</Label>
              <Input type="text" defaultValue={config.tun_device} name="tun_device" />
            </FormGroup>

            <FormGroup controlId="formUpstream">
              <Label component={null}>{t("dnstt.upstream_dns")}</Label>
              <Input type="text" defaultValue={config.upstream_dns} name="upstream_dns" />
            </FormGroup>

            <FormGroup controlId="formTld">
              <Label component={null}>{t("dnstt.tld")}</Label>
              <Input type="text" defaultValue={config.tld} name="tld" />
            </FormGroup>
          </Form>
        </CardBody>
      </Card>

      {/* NS Record Guide */}
      {nsGuide && (
        <Card mt-4>
          <CardHeader>
            <h5 className="card-title">{t("dnstt.ns_guide")}</h5>
          </CardHeader>
          <CardBody>
            <TextArea
              rows={10}
              className="form-control"
              defaultValue={nsGuide}
              readOnly
            />
          </CardBody>
        </Card>
      )}

      {/* Key Status */}
      {keyStatus.action !== "not-generated" && (
        <Alert variant={keyStatus.message.includes("successfully") ? "success" : "danger"}>
          {keyStatus.message}
        </Alert>
      )}
    </Container>
  );
};

// Translations
const dnsttTranslations = {
  title: "DNSTT DNS Tunnel",
  config: "Configuration",
  generate_keys: "Generate Keys",
  get_keys: "Get Keys",
  ns_guide: "NS Record Setup Guide",
};