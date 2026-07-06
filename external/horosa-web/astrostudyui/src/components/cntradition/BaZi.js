import { Component } from 'react';
import { Row, Col, Tabs, DatePicker, Input, Button, Card, Select } from 'antd';
import CnTraditionInput from './CnTraditionInput';
import * as Constants from '../../utils/constants';
import request from '../../utils/request';
import PaiBaZi from './PaiBaZi';
import Gods from './Gods';
import GanHeCong from './GanHeCong';
import ZiHeCong from './ZiHeCong';
import MainDirection from './MainDirection';
import SmallDirection from './SmallDirection';
import MainDirectionSimple from './MainDirectionSimple';
import BaZiZhangSheng from './BaZiZhangSheng';
import FourZhuGuaDesc from './FourZhuGuaDesc';

const TabPane = Tabs.TabPane;

const BaZiOptKey = 'baziopt';

class BaZi extends Component{
	constructor(props) {
		super(props);

		let bzopt = localStorage.getItem(BaZiOptKey);
		if(bzopt){
			bzopt = JSON.parse(bzopt);
		}else{
			bzopt = {
				onlyZiGanShen: true,
			};
		}	

		this.state = {
			result: null,
			baziOpt: bzopt,
		};

		this.unmounted = false;

		this.requestBazi = this.requestBazi.bind(this);
		this.genParams = this.genParams.bind(this);
		this.onFieldsChange = this.onFieldsChange.bind(this);
		this.onBaziOptChange = this.onBaziOptChange.bind(this);

		if(this.props.hook){
			this.props.hook.fun = (fields)=>{
				if(this.unmounted){
					return;
				}
				this.requestBazi(fields);
			};
		}

	}

	onFieldsChange(field){
		if(this.props.dispatch && this.props.fields){
			let flds = {
				fields: {
					...this.props.fields,
					...field,
				}
			};
			this.props.dispatch({
				type: 'astro/save',
				payload: flds
			});
			this.requestBazi(flds.fields);
		}
	}
	
	onBaziOptChange(opt){
		this.setState({
			baziOpt: opt,
		}, ()=>{
			localStorage.setItem(BaZiOptKey, JSON.stringify(opt));
		});
	}

	genParams(fields){
		let flds = fields ? fields : this.props.fields;
		const params = {
			date: flds.date.value.format('YYYY-MM-DD'),
			time: flds.time.value.format('HH:mm:ss'),
			zone: flds.zone.value,
			lon: flds.lon.value,
			lat: flds.lat.value,
			gpsLat: flds.gpsLat.value,
			gpsLon: flds.gpsLon.value,
			gender: flds.gender.value,
			timeAlg: flds.timeAlg.value,
			phaseType: flds.phaseType.value,
			godKeyPos: flds.godKeyPos.value,
			after23NewDay: flds.after23NewDay.value,
			adjustJieqi: flds.adjustJieqi.value,
		}
		return params;
	}

	async requestBazi(fields){
		if(fields === undefined || fields === null){
			return;
		}
		const params = this.genParams(fields);

		const data = await request(`${Constants.ServerRoot}/bazi/direct`, {
			body: JSON.stringify(params),
		});
		const result = data[Constants.ResultKey]

		const st = {
			result: result,
		};

		this.setState(st);
	}


	componentDidMount(){
		this.unmounted = false;
		if(this.props.fields){
			this.requestBazi(this.props.fields);
		}
	}

	componentWillUnmount(){
		this.unmounted = true;
	}

	render(){
		let height = this.props.height ? this.props.height : 760;
		if(height === '100%'){
			height = 'calc(100% - 80px)'
		}else{
			height = height - 80;
		}
		let tabHeight = height - 20;

		let bazi = this.state.result ? this.state.result.bazi : {};

		return (
			<div>
				<Row gutter={6}>
					<Col span={13}>
						<PaiBaZi value={bazi} height={height+140} fields={this.props.fields} baziOpt={this.state.baziOpt} />
					</Col>
					<Col span={11}>
						<Row>
							<Col span={24}>
								<CnTraditionInput 
									fields={this.props.fields} 
									baziOpt={this.state.baziOpt}
									onFieldsChange={this.onFieldsChange}
									onBaziOptChange={this.onBaziOptChange}
								/>
							</Col>
							<Col span={24}>
								<Tabs defaultActiveKey="0" tabPosition='top'>
									<TabPane tab="行运概略" key="0">
										<MainDirectionSimple value={bazi} height={tabHeight} />
									</TabPane>
									<TabPane tab="卦释" key="1">
										<FourZhuGuaDesc value={bazi.fourColumns} height={tabHeight} />
									</TabPane>
									<TabPane tab="十二长生" key="2">
										<BaZiZhangSheng value={bazi} height={tabHeight} />
									</TabPane>
									<TabPane tab="神煞" key="3">
										<Gods value={bazi.fourColumns} height={tabHeight} />
									</TabPane>
									<TabPane tab="大运" key="4">
										<MainDirection value={bazi} height={tabHeight} />
									</TabPane>
									<TabPane tab="小运" key="5">
										<SmallDirection value={bazi} height={tabHeight} />
									</TabPane>
									<TabPane tab="天干" key="6">
										<GanHeCong value={bazi.fourColumns} height={tabHeight} />
									</TabPane>
									<TabPane tab="地支" key="7">
										<ZiHeCong value={bazi.fourColumns} height={tabHeight} />
									</TabPane>
								</Tabs>
							</Col>
						</Row>
					</Col>
				</Row>
			</div>
		);
	}

}

export default BaZi;

